"""S5 native XY wizard policy. No raw messages, coordinates or file writes from clients."""
import math
import time

WIZARD = 'CALIBRATE_XY_AXIS_WIZARD'
FINAL = 'XY_OFFSET_CALIBRATED'
REMOVE = 'REMOVE_GLASS_PLATE'
SHEET = 'PLACE_PLATE_ON_SHEET'
NOTICES = {
    REMOVE: 'Pattern complete. Follow the S5 removal prompt. Remove the cooled glass with the lines attached. Use the sheet only after printing, outside the printer.',
    SHEET: 'Place the glass on the XY calibration sheet outside the printer. Identify the best aligned X and Y lines.',
    'X_OFFSET': 'Report both signed sheet readings, X then Y, in half steps. Do not enter millimeters.',
    'Y_OFFSET': 'X has been entered. Verify X before continuing with Y.',
    FINAL: 'Check both saved readings. Clean and reinstall the glass and secure its clips before finishing.',
    'PRINT': 'Printing the calibration lines. Keep the sheet outside the printer.',
    'WAIT_SAFE_BED_TEMPERATURE': 'Wait for cooldown and the removal prompt.',
}
NEXT = {REMOVE: SHEET, SHEET: 'X_OFFSET', 'X_OFFSET': 'Y_OFFSET', 'Y_OFFSET': FINAL, FINAL: None}


def valid_index(value):
    return type(value) in (int, float) and -20 <= value <= 20 and value * 2 == int(value * 2)


def mm(reading):
    if not valid_index(reading):
        raise ValueError('Use signed line numbers -20 through 20 in steps of 0.5')
    return reading * (3 - 120 / 41)


def matches(state, readings):
    def check(axis):
        expected = mm(readings[axis])
        return (state['indexes'].get(axis) == readings[axis] and
                all(type(v) in (float, int) and math.isclose(v, expected, abs_tol=1e-7)
                    for v in (state['active_mm'].get(axis), state['stored_mm'].get(axis))))
    return {axis: check(axis) for axis in readings}


def review(state, args, supported):
    action = args.get('action')
    step = state['step']
    if not supported or not state['identity'] or state.get('firmware_ok') is False:
        raise ValueError('Unsupported firmware or missing ordered core identity')
    required = {'start': {'bed_is_clear', 'both_materials_loaded'},
                'removed': {'glass_removed'}, 'on_sheet': {'glass_on_sheet'},
                'apply': {'x', 'y'}, 'finish': {'x', 'y', 'clean_glass_installed'},
                'abort': set()}
    if action not in required or set(args) != required[action] | {'action'}:
        raise ValueError('Missing or unexpected action fields')
    if any(args[k] is not True for k in required[action] - {'x', 'y'}):
        raise ValueError('Physical confirmation required')
    if action != 'abort' and state['blockers']:
        raise ValueError('Blocked: ' + ', '.join(state['blockers']))
    if action == 'start':
        if step is not None or state['procedures'] or not state['ready']:
            raise ValueError('Requires idle S5, idle empty queue, glass, both cores/materials and available wizard')
    elif not step:
        raise ValueError('No active XY calibration wizard')
    elif action == 'abort':
        if step == FINAL:
            raise ValueError('Offsets already committed. Abort cannot promise rollback.')
    elif step not in {'removed': [REMOVE], 'on_sheet': [SHEET],
                      'apply': ['X_OFFSET', 'Y_OFFSET'], 'finish': [FINAL]}[action]:
        raise ValueError('Unexpected wizard step')
    if action in ('apply', 'finish'):
        values = {a: args[a] for a in ('x', 'y')}
        proposed = {a: mm(v) for a, v in values.items()}
        verified = matches(state, values)
        if step == 'Y_OFFSET' and not verified['x']:
            raise ValueError('Existing X does not match approved reading in live and saved offsets')
        if step == FINAL and not all(verified.values()):
            raise ValueError('Saved values not verified. Do not finish.')
        return {'readings': values, 'proposed_mm': proposed}
    return {}


def fingerprint_xy(state):
    import hashlib
    import json
    return hashlib.sha256(json.dumps(state, sort_keys=True, allow_nan=False).encode()).hexdigest()


def execute(read, send, args, expected, supported, pause=time.sleep):
    initial = read()
    proposal = review(initial, args, supported)
    if fingerprint_xy(initial) != expected:
        raise ValueError('Calibration state changed. Review again.')
    action = args['action']
    current = initial
    messages = []
    if action == 'apply':
        axes = ['x', 'y'] if initial['step'] == 'X_OFFSET' else ['y']
    else:
        axes = [None]
    for axis in axes:
        before = read()
        if before != current:
            raise ValueError('Printer changed before write. Inspect status, including any partial X change.')
        review(before, args, supported)
        if axis:
            value = float(args[axis]) or 0.0
            message = 'USER_INPUT %.1f' % value
        else:
            message = {'start': 'START', 'abort': 'ABORT'}.get(action, 'CONTINUE')
        if not send(message):
            raise ValueError('Native command rejected. Inspect status before any further action.')
        messages.append(message)
        for _ in range(8):
            pause(0.35)
            current = read()
            if current['identity'] != initial['identity']:
                raise ValueError('Core pair or controller changed. Check the printer.')
            if action in ('start', 'abort'):
                advanced = bool(current['step']) == (action == 'start')
            else:
                advanced = current['step'] == NEXT[before['step']]
            if advanced and (not axis or matches(current, {axis: args[axis]})[axis]):
                break
            if current['step'] != before['step'] and not advanced:
                break
        if not advanced or (axis and not matches(current, {axis: args[axis]})[axis]):
            break
        if axis == 'x' and (current['blockers'] or current['pattern'] != initial['pattern']
                            or current.get('cores') != initial.get('cores')):
            break
    result = {'state': current, 'sent': messages, 'automatic_retry': False,
              'transition_verified': advanced and (action != 'apply' or current['step'] == FINAL)}
    if proposal:
        result['verified_axes'] = matches(current, proposal['readings'])
        result['saved_verified'] = (result['transition_verified'] and current.get('firmware_ok', True)
                                    and all(result['verified_axes'].values()))
    return result
