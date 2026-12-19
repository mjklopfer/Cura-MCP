"""Pure acknowledgement policy; no network, credentials, firmware edits or IO."""
import hashlib
import json

SUPPORTED_FIRMWARE = '.'.join(('9', '0', '3', '0'))
MATERIAL_MISMATCH_CODE = 25
WARNING_LEVEL = 4
CLEANUP_STEPS = {'WAIT_FOR_CLEANUP', 'WAIT_FOR_PRE_PRINT_ABORTED_CLEANUP'}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def fingerprint(state):
    return digest(state)


def material_context(state):
    procedures = state.get('procedures', {})
    return (state.get('job_state') == 'pre_print' and procedures.get('PRE_PRINT_SETUP') == 'CHECK') or (
        state.get('job_state') in ('pre_print', 'paused', 'wait_user_action') and
        'CHANGE_MATERIAL_WIZARD' in procedures)


def inspect_prompts(state):
    supported = state.get('firmware') == SUPPORTED_FIRMWARE
    prompts = []
    job = state.get('job_uuid')
    procedures = state.get('procedures', {})
    faults = state.get('faults', [])
    blockers = [f for f in faults if f.get('level', 255) <= WARNING_LEVEL and not (
                f.get('code') == MATERIAL_MISMATCH_CODE and f.get('level') == WARNING_LEVEL)]
    bed_blocked = any(f.get('level', 255) <= WARNING_LEVEL for f in faults)
    if job and state.get('job_state') == 'wait_cleanup' and procedures.get('PRINT') in CLEANUP_STEPS:
        prompts.append({
            'prompt_id': digest(['bed_clear', job, procedures['PRINT']]), 'kind': 'bed_clear',
            'job_uuid': job, 'job_name': state.get('job_name'), 'can_acknowledge': supported and not bed_blocked,
            'required_confirmation': {'bed_is_clear': True},
            'effect': 'Acknowledge the physically cleared bed; the next queued job may start.',
            'blocked_reason': 'Unsupported firmware or another warning/error is active.' if not supported or bed_blocked else None})
    for fault in faults:
        if fault.get('code') != MATERIAL_MISMATCH_CODE or fault.get('level') != WARNING_LEVEL:
            continue
        if not job or not fault.get('uuid'):
            continue
        loaded = fault.get('loaded_material', '')
        required = fault.get('required_material', '')
        same_type = bool(loaded and required and loaded.casefold() == required.casefold())
        # The native clear method addresses level/code, not UUID; refuse ambiguous duplicates.
        unique = sum(1 for f in faults if f.get('code') == MATERIAL_MISMATCH_CODE and
                     f.get('level') == WARNING_LEVEL) == 1
        valid_position = type(fault.get('position')) is int and fault['position'] in (1, 2)
        allowed = supported and not blockers and unique and valid_position and material_context(state)
        prompts.append({
            'prompt_id': digest(['material_substitution', job, fault['uuid']]),
            'kind': 'material_substitution', 'job_uuid': job, 'job_name': state.get('job_name'),
            'fault_uuid': fault['uuid'], 'position': fault.get('position'),
            'loaded_material': loaded, 'required_material': required, 'can_acknowledge': allowed,
            'required_confirmation': {'material_is_loaded': True, 'loaded_material': loaded},
            'reported_type_mismatch': not same_type,
            'override_available': True,
            'mismatch_warning': None if same_type else 'MATERIAL TYPE MISMATCH: printer reports %s; job requires %s. Explicit override is available; confirm what is actually loaded.' % (loaded or 'unknown', required or 'unknown'),
            'effect': 'Accept this material substitution for the current job only; profiles and temperatures are unchanged.',
            'blocked_reason': None if allowed else 'Requires supported firmware, one material warning, a recognized waiting step and no other warning/error.'})
    return {'firmware_supported': supported, 'printer_state': state.get('printer_state'),
            'job_state': state.get('job_state'), 'job_uuid': job, 'job_name': state.get('job_name'),
            'prompts': prompts, 'other_warning_or_error_count': len(blockers),
            'unsupported_prompts_are_not_dismissed': True}


def plan_prompt(state, prompt_id, values):
    if not isinstance(values, dict):
        raise ValueError('Exact confirmation values are required')
    prompt = next((p for p in inspect_prompts(state)['prompts'] if p['prompt_id'] == prompt_id), None)
    if prompt is None or not prompt['can_acknowledge']:
        raise ValueError('Prompt missing, changed, unsupported or blocked; inspect printer_prompts again')
    if prompt['kind'] == 'bed_clear':
        if set(values) != {'bed_is_clear'} or values['bed_is_clear'] is not True:
            raise ValueError('Confirm the physical bed is clear before acknowledging cleanup')
        command = {'method': 'messageProcedure', 'procedure': 'PRINT', 'message': 'PRINTER_CLEANED'}
    else:
        required_keys = {'material_is_loaded', 'loaded_material'}
        if not required_keys <= set(values) or set(values) - required_keys - {'allow_material_type_mismatch'} or values['material_is_loaded'] is not True:
            raise ValueError('Confirm the actual material is physically loaded')
        loaded = values['loaded_material']
        if not isinstance(loaded, str) or not loaded.strip() or len(loaded) > 80:
            raise ValueError('Confirm the actual loaded material type')
        if 'allow_material_type_mismatch' in values and type(values['allow_material_type_mismatch']) is not bool:
            raise ValueError('allow_material_type_mismatch must be boolean')
        matches = lambda value: bool(value) and loaded.strip().casefold() == value.strip().casefold()
        mismatch = prompt['reported_type_mismatch'] or not matches(prompt['loaded_material']) or not matches(prompt['required_material'])
        if mismatch and values.get('allow_material_type_mismatch') is not True:
            raise ValueError('MATERIAL TYPE MISMATCH: printer reports %s; job requires %s; user confirms %s. Set allow_material_type_mismatch=true to explicitly override; job temperatures/profile will not change.' % (prompt['loaded_material'] or 'unknown', prompt['required_material'] or 'unknown', loaded))
        prompt = dict(prompt, confirmed_loaded_material=loaded, material_mismatch=mismatch,
                      material_type_override=mismatch and values.get('allow_material_type_mismatch') is True)
        if mismatch:
            prompt['mismatch_warning'] = 'MATERIAL TYPE MISMATCH: printer reports %s; job requires %s; user confirms %s. Explicit override approved; temperatures/profile are unchanged.' % (prompt['loaded_material'] or 'unknown', prompt['required_material'] or 'unknown', loaded)
        command = {'method': 'clear_material_warning', 'level': WARNING_LEVEL, 'code': MATERIAL_MISMATCH_CODE}
    return {'allowed': True, 'prompt': prompt, 'fingerprint': fingerprint(state), 'command': command}


def acknowledge_prompt(read_state, send, prompt_id, values, expected_fingerprint):
    state = read_state()
    if fingerprint(state) != expected_fingerprint:
        raise ValueError('Printer, job, procedure or warning changed after confirmation')
    plan = plan_prompt(state, prompt_id, values)
    # Recheck the exact waiting step and warning identity immediately before the write.
    if fingerprint(read_state()) != expected_fingerprint:
        raise ValueError('Printer state changed immediately before acknowledgement')
    accepted = send(plan['command'])
    if accepted is False:
        raise ValueError('Printer rejected acknowledgement; inspect before any retry')
    after = inspect_prompts(read_state())
    still_pending = any(p['prompt_id'] == prompt_id for p in after['prompts'])
    return {'requested': True, 'acknowledged': not still_pending, 'still_pending': still_pending,
            'kind': plan['prompt']['kind'], 'job_uuid': plan['prompt']['job_uuid'], 'approved_prompt': plan['prompt'],
            'after': after, 'automatic_retry': False}
