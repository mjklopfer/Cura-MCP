"""Runs on the printer after the pure policy source. Native DBus; no UI/firmware patch."""
import json
import urllib.error
import urllib.request
import dbus


def read_api(path):
    with urllib.request.urlopen('http://127.0.0.1/api/v1' + path, timeout=5) as response:
        return json.load(response)


bus = dbus.SystemBus()
printer = dbus.Interface(bus.get_object('nl.ultimaker.printer', '/nl/ultimaker/printer'), 'nl.ultimaker')
faults_service = dbus.Interface(bus.get_object('nl.ultimaker.Marvin1', '/nl/ultimaker/Marvin1'), 'nl.ultimaker.Marvin1')


def verified_firmware():
    version = read_api('/system/firmware')
    # S5 local REST omits the final zero. Never infer that component.
    if not isinstance(version, str) or version + '.0' != SUPPORTED_FIRMWARE:
        return version
    try:
        with urllib.request.urlopen('http://127.0.0.1/cluster-api/v1/printers/', timeout=5) as response:
            rows = json.load(response)
    except (OSError, ValueError):
        return version
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        return version
    hosts = [row for row in rows if row.get('is_host') is True]
    if (len(hosts) == 1 and hosts[0].get('machine_variant') == 'Ultimaker S5'
            and hosts[0].get('firmware_version') == SUPPORTED_FIRMWARE
            and hosts[0].get('firmware_update_status') == 'up_to_date'):
        return hosts[0]['firmware_version']
    return version


def read_state():
    try:
        job = read_api('/print_job')
    except urllib.error.HTTPError as exc:
        exc.close()
        if exc.code != 404 or read_api('/printer/status') != 'idle':
            raise
        job = {}
    if not isinstance(job, dict):
        job = {}
    faults = []
    for row in faults_service.getAllFaults():
        # Never load or return the firmware's pickled exception payload.
        level, code, _message, data, uid, timestamp, _exception = row
        fault = {'level': int(level), 'code': int(code), 'uuid': str(uid), 'timestamp': float(timestamp)}
        if int(code) == MATERIAL_MISMATCH_CODE:
            position = data.get('display_hotend_nr')
            fault.update(position=int(position) if position is not None else None,
                         loaded_material=str(data.get('material_type_selected', ''))[:80],
                         required_material=str(data.get('material_type_print', ''))[:80])
        faults.append(fault)
    return {'firmware': verified_firmware(), 'printer_state': read_api('/printer/status'),
            'job_uuid': job.get('uuid'), 'job_name': job.get('name'), 'job_state': job.get('state'),
            'procedures': {str(k): str(v) for k, v in printer.getActiveProcedures()},
            'faults': sorted(faults, key=lambda f: f['uuid'])}


def send(command):
    if command == {'method': 'messageProcedure', 'procedure': 'PRINT', 'message': 'PRINTER_CLEANED'}:
        return bool(printer.messageProcedure('PRINT', 'PRINTER_CLEANED'))
    if command == {'method': 'clear_material_warning', 'level': WARNING_LEVEL, 'code': MATERIAL_MISMATCH_CODE}:
        faults_service.clear(dbus.Byte(WARNING_LEVEL), dbus.UInt16(MATERIAL_MISMATCH_CODE))
        return True
    raise ValueError('Non-allowlisted printer acknowledgement')


operation = request.get('operation')
if operation in ('xy_status', 'xy_plan', 'xy_execute'):
    print(json.dumps(handle_xy(), allow_nan=False))
elif operation == 'inspect_prompts':
    print(json.dumps(inspect_prompts(read_state())))
else:
    state = read_state()
    legacy = request.get('action') == 'clear_bed'
    if legacy:
        candidates = [p for p in inspect_prompts(state)['prompts'] if p['kind'] == 'bed_clear']
        if len(candidates) != 1:
            raise ValueError('No recognized bed-clear prompt; inspect printer_prompts')
        prompt_id = candidates[0]['prompt_id']
    else:
        prompt_id = request.get('prompt_id')
    values = request.get('values', {})
    if operation in ('plan_prompt', 'plan'):
        print(json.dumps(plan_prompt(state, prompt_id, values)))
    elif operation in ('acknowledge_prompt', 'apply'):
        print(json.dumps(acknowledge_prompt(read_state, send, prompt_id, values, request.get('fingerprint'))))
    else:
        raise ValueError('Unsupported prompt operation')
