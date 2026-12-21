"""Executed with the pinned prompt adapter on the printer, using Python 3.7."""
from pathlib import Path


def cluster(path):
    with urllib.request.urlopen('http://127.0.0.1/cluster-api/v1/' + path, timeout=4) as r:
        return json.load(r)


def read_xy():
    hosts = [h for h in cluster('printers/') if h.get('is_host') is True]
    if len(hosts) != 1 or hosts[0].get('machine_variant') != 'Ultimaker S5':
        raise ValueError('Expected one local S5')
    host = hosts[0]
    config = {e['extruder_index']: e for e in host['configuration']}
    version = verified_firmware()
    procedures = {str(k): str(v) for k, v in printer.getActiveProcedures()}
    step = procedures.get(WIZARD)
    blockers = []
    firmware_ok = version == host.get('firmware_version') == SUPPORTED_FIRMWARE
    if not firmware_ok:
        blockers.append('Unsupported firmware')
    if host.get('firmware_update_status') != 'up_to_date':
        blockers.append('Check firmware update status')
    if any(int(f[0]) <= WARNING_LEVEL for f in faults_service.getAllFaults()):
        blockers.append('Active printer warning or fault')
    if host.get('build_plate', {}).get('type') != 'glass':
        blockers.append('Requires glass plate')
    if cluster('print_jobs/queued') != []:
        blockers.append('Queue not empty')
    if cluster('print_jobs/printing') != []:
        blockers.append('Cluster print active')
    if host.get('material_station', {}).get('status') != 'unavailable':
        blockers.append('Material Station selection requires the touchscreen')
    cores, serials = [], []
    for i in (0, 1):
        e = read_api('/printer/heads/0/extruders/%d' % i)
        h = e['hotend']
        serials.append(h.get('serial'))
        material = config[i].get('material') or {}
        guid = e['active_material'].get('guid')
        if (not h.get('id') or config[i].get('print_core_id') != h['id'] or not material.get('material')
                or not guid or guid != material.get('guid') or str(guid).replace('-', '').strip('0') == ''):
            blockers.append('Check core and material at position %d' % (i + 1))
        cores.append({'position': i + 1, 'side': ('left','right')[i], 'core': h.get('id'),
                      'material': material.get('material'), 'material_id': guid})
    identity = None
    saved = {}
    if all(serials) and serials[0] != serials[1]:
        identity = digest([host['uuid'], serials, Path('/proc/sys/kernel/random/boot_id').read_text().strip()])
        pocket = json.loads(Path('/var/lib/griffin/printer_preferences.json').read_text())['NOZZLE_OFFSET']
        saved = pocket.get('-'.join(serials) + '-1', {})
    indexes = printer.getXyOffsetIndexes()
    status = read_api('/printer/status')
    pattern = Path('/tmp/testPattern.gcode')
    stamp = pattern.stat().st_mtime_ns if pattern.is_file() and step else None
    if step in (REMOVE, SHEET, 'X_OFFSET', 'Y_OFFSET', FINAL):
        if set(procedures) != {WIZARD}:
            blockers.append('Another procedure active')
        if not 0 <= read_api('/printer/bed/temperature')['current'] <= 50:
            blockers.append('Wait for bed cooldown')
    available = any(k == WIZARD and bool(v) for k, v in printer.getAvailableProcedures())
    return {'firmware': version, 'firmware_ok': firmware_ok, 'identity': identity, 'cores': cores, 'procedures': procedures,
            'step': step, 'printer_state': status, 'pattern': stamp, 'blockers': blockers,
            'ready': bool(identity and available and not procedures and not blockers and status == 'idle'
                          and host.get('status') == 'idle' and host.get('enabled') is True and not host.get('reserved_by')),
            'notice': NOTICES.get(step, 'Follow the native wizard. No automatic advance.' if step else 'No XY wizard active.'),
            'indexes': {a: float(indexes[a.upper()]) for a in 'xy'},
            'active_mm': {a: h['offset'].get(a) for a in 'xy'},
            'stored_mm': {a: saved.get(a + '_offset_PROPERTY', {}).get('value') for a in 'xy'},
            'saved_revision': {a: saved.get(a + '_offset_PROPERTY', {}).get('last_changed') for a in 'xy'}}


def send_xy(message):
    if message == 'START':
        return bool(printer.startProcedure(WIZARD, dbus.Dictionary({}, signature='sv')))
    return bool(printer.messageProcedure(WIZARD, message))


def handle_xy():
    action = request['operation']
    args = request.get('values', {})
    state = read_xy()
    supported = state['firmware_ok']
    if action == 'xy_status':
        result = {'state': state}
        if args:
            if set(args) != {'x', 'y'}:
                raise ValueError('Provide both expected readings')
            result['verified_axes'] = matches(state, args)
            result['saved_verified'] = bool(supported and state['identity'] and state['step'] in (None, FINAL)
                                            and all(result['verified_axes'].values()))
        return result
    if action == 'xy_plan':
        return {'state': state, 'proposal': review(state, args, supported), 'fingerprint': fingerprint_xy(state)}
    if action == 'xy_execute':
        import fcntl
        import os
        # Serialize bridge writes on the printer. The touchscreen is independent.
        fd = os.open('/run', os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return execute(read_xy, send_xy, args, request['fingerprint'], supported)
        finally:
            os.close(fd)
    raise ValueError('Unknown calibration operation')
