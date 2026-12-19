"""Bounded read-only PRINT metadata sampling; no commands, subscriptions or writes."""
from datetime import datetime, timezone
import json
import math


def integer(value, low=-1000, high=1000000):
    if isinstance(value, bool) or type(value).__name__ == 'Boolean':
        return None
    if not isinstance(value, (int, float)) or not math.isfinite(value) or value != int(value):
        return None
    return int(value) if low <= value <= high else None


def finite(value, low=0, high=1e12):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return float(value) if low <= value <= high else None


def progress_payload(before, metadata, after, position, checked_at):
    before, after = before or {}, after or {}
    result = {'checked_at':checked_at,'read_only':True,'source':'native_PRINT_metadata_via_pinned_ssh',
              'job_uuid':after.get('uuid'),'job_name':after.get('name'),'job_state':after.get('state'),
              'available':True,'layer_values_available':False,'cura_preview_layer':None,
              'layer_reference':'Parsed/queued G-code marker; not instantaneous physical execution',
              'warnings':[]}
    uid = after.get('uuid')
    if uid != before.get('uuid'):
        result.update(available=False,reason='Job changed during sampling; discard this reference')
        return result
    if not uid:
        result.update(reason='No active native print job')
        return result
    metadata = metadata or {}
    if not metadata or str(metadata.get('uuid','')) != str(uid):
        result.update(reason='Native layer metadata unavailable or belongs to a different job')
        return result
    first = integer(metadata.get('first_layer'))
    layer = integer(metadata.get('layer_nr'))
    total = integer(metadata.get('layer_total'), 1)
    result.update(first_layer=first,layer_nr=layer,layer_total=total,
                  active_step=str(metadata.get('active_step',''))[:100],
                  time_elapsed=finite(metadata.get('time_elapsed')),
                  time_remaining=finite(metadata.get('time_remaining')),
                  time_total=finite(metadata.get('time_total')),
                  progress=finite(metadata.get('progress'),0,1))
    valid = first is not None and layer is not None and total is not None and layer >= first and layer < total
    result['layer_values_available'] = valid
    if valid and first == 0:
        result['cura_preview_layer'] = layer
        result['layer_number_display'] = layer+1
    elif valid:
        result['warnings'].append('Nonzero/negative first layer: map raw markers to Cura preview indices before navigating')
    else:
        result['warnings'].append('Layer values are missing, invalid or not initialized; do not select a guessed layer')
    if isinstance(position, dict):
        coords={k:finite(position.get(k),-100000,100000) for k in ('x','y','z')}
        if all(v is not None for v in coords.values()):result['reported_position_mm']=coords
    result['warnings'].append('Buffering, Z hops and capture timing can offset physical geometry; cross-check the camera and exact job toolpath')
    return result


def main(request):
    if request != {'operation':'inspect_progress'}:
        raise ValueError('Only the fixed read-only inspect_progress request is allowed')
    import signal
    import urllib.error
    import urllib.request
    import dbus
    signal.alarm(15)  # This helper process only; no printer service alarm/state changes.

    def read(path, optional=False):
        try:
            with urllib.request.urlopen('http://127.0.0.1/api/v1'+path,timeout=3) as response:
                data=response.read(128*1024+1)
                if len(data)>128*1024:raise ValueError('Progress response exceeds size limit')
                return json.loads(data.decode())
        except urllib.error.HTTPError as error:
            if optional and error.code==404:return None
            raise

    started_at=datetime.now(timezone.utc).isoformat()
    before=read('/print_job',True)
    metadata=None
    if isinstance(before,dict) and before.get('uuid'):
        try:
            obj=dbus.SystemBus().get_object('nl.ultimaker.printer','/nl/ultimaker/printer',introspect=False)
            printer=dbus.Interface(obj,'nl.ultimaker')
            metadata=printer.getProcedureMetaData('PRINT',signature='s',timeout=4)
        except dbus.DBusException:
            metadata=None
    try:position=read('/printer/heads/0/position') if metadata else None
    except Exception:position=None
    after=read('/print_job',True)
    result=progress_payload(before,metadata,after,position,datetime.now(timezone.utc).isoformat())
    result['sample_started_at']=started_at
    print(json.dumps(result,allow_nan=False))


if __name__=='__main__':
    main(request)
