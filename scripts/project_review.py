"""Read bounded native Cura project parameters without importing or executing them."""
import configparser
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile


def inspect_project(filename):
    path = Path(filename)
    if not path.is_absolute() or path.suffix.lower() != '.3mf' or path.stat().st_size > 128 * 1024 * 1024:
        raise ValueError('Expected an absolute native .3mf project under 128 MiB')
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(65536), b''):digest.update(chunk)
    configs = {};total = 0
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            member = PurePosixPath(info.filename)
            if not member.parts or member.parts[0] != 'Cura' or member.suffix != '.cfg':continue
            if '..' in member.parts or len(configs) >= 256 or info.file_size > 1024 * 1024:
                raise ValueError('Project configuration exceeds safe review limits')
            total += info.file_size
            if total > 16 * 1024 * 1024:raise ValueError('Project configuration exceeds safe review limits')
            parser = configparser.ConfigParser(interpolation=None)
            parser.read_string(archive.read(info).decode('utf-8-sig'))
            name = member.name
            for suffix in ('.inst.cfg', '.global.cfg', '.extruder.cfg', '.cfg'):
                if name.endswith(suffix):name = name[:-len(suffix)];break
            if name in configs:raise ValueError('Ambiguous project configuration ID')
            configs[name] = parser
    scopes = []
    for identifier, cfg in configs.items():
        kind = cfg.get('metadata', 'type', fallback='')
        if kind not in ('machine', 'extruder_train'):continue
        if not cfg.has_section('containers'):continue
        values = {};containers = dict(cfg['containers'])
        for index, container_id in sorted(containers.items(), key=lambda x:int(x[0]), reverse=True):
            container = configs.get(container_id)
            if container is None or not container.has_section('values'):continue
            for key, raw in container['values'].items():
                if len(raw) > 8192:raise ValueError('Project setting exceeds review size limit')
                values[key] = {'project_value':raw, 'source':container.get('general','name',fallback=container_id),
                               'expression':raw.startswith('=')}
        if len(values) > 500:raise ValueError('Too many explicit settings for one review scope')
        def label(index):
            cid = containers.get(str(index), '')
            return configs[cid].get('general','name',fallback=cid) if cid in configs else cid
        scopes.append({'scope':'global' if kind == 'machine' else 'extruder',
                       'extruder':int(cfg.get('metadata','position')) if kind == 'extruder_train' else None,
                       'name':cfg.get('general','name',fallback=identifier),
                       'enabled':cfg.getboolean('metadata','enabled',fallback=True),
                       'definition':containers.get('7'), 'quality':label(3), 'material':label(4),
                       'core':label(5), 'settings':values,
                       'post_processing_scripts':cfg.get('metadata','post_processing_scripts',fallback='')})
    if not any(s['scope'] == 'global' for s in scopes):raise ValueError('No native Cura machine configuration found')
    return {'file_name':path.name,'sha256':digest.hexdigest(),'scopes':scopes,
            'note':'Explicit saved values and formulas only; source expressions are not evaluated. No geometry, scripts or project settings were loaded.'}


if __name__ == '__main__':
    try:print(json.dumps(inspect_project(json.load(sys.stdin)['file_path'])))
    except Exception:print(json.dumps({'error':'Cannot safely review this native project; check file format, configuration IDs and size limits.'}));sys.exit(1)
