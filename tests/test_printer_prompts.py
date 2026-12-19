import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('prompt_policy', Path(__file__).parents[1] / 'scripts/printer_prompt_policy.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


def state(material=False):
    return {'firmware': p.SUPPORTED_FIRMWARE, 'printer_state': 'printing', 'job_uuid': 'job-a',
            'job_name': 'sample', 'job_state': 'pre_print' if material else 'wait_cleanup',
            'procedures': {'PRE_PRINT_SETUP': 'CHECK'} if material else {'PRINT': 'WAIT_FOR_CLEANUP'},
            'faults': [{'level': 4, 'code': 25, 'uuid': 'fault-a', 'timestamp': 1.0,
                        'position': 2, 'loaded_material': 'PLA', 'required_material': 'PLA'}] if material else []}


class PromptPolicyTest(unittest.TestCase):
    def prompt(self, s):
        return p.inspect_prompts(s)['prompts'][0]

    def test_clear_bed_requires_cleanup_and_exact_waiting_step(self):
        for phase in ('printing', 'pre_print', 'post_print', 'paused', 'none'):
            s = state();s['job_state'] = phase
            self.assertEqual(p.inspect_prompts(s)['prompts'], [])
        for step in ('EXTRUDE', 'HEATUP', 'WAIT_FOR_COOLDOWN', 'unknown'):
            s = state();s['procedures']['PRINT'] = step
            self.assertEqual(p.inspect_prompts(s)['prompts'], [])
        self.assertTrue(self.prompt(state())['can_acknowledge'])

    def test_physical_bed_confirmation_is_not_optional(self):
        s = state();pid = self.prompt(s)['prompt_id']
        for values in ({}, {'bed_is_clear': False}, {'bed_is_clear': 1}, {'bed_is_clear': True, 'force': True}):
            with self.assertRaises(ValueError):p.plan_prompt(s, pid, values)
        self.assertEqual(p.plan_prompt(s, pid, {'bed_is_clear': True})['command']['message'], 'PRINTER_CLEANED')

    def test_material_warning_uses_exact_job_fault_and_position(self):
        s = state(True);pid = self.prompt(s)['prompt_id']
        plan = p.plan_prompt(s, pid, {'material_is_loaded': True, 'loaded_material': 'PLA'})
        self.assertEqual(plan['command'], {'method': 'clear_material_warning', 'level': 4, 'code': 25})
        self.assertFalse(plan['prompt']['material_type_override'])
        for key, value in (('job_uuid', 'job-b'),):
            changed = copy.deepcopy(s);changed[key] = value
            with self.assertRaises(ValueError):p.plan_prompt(changed, pid, {'material_is_loaded': True, 'loaded_material': 'PLA'})
        changed = copy.deepcopy(s);changed['faults'][0]['uuid'] = 'fault-b'
        with self.assertRaises(ValueError):p.plan_prompt(changed, pid, {'material_is_loaded': True, 'loaded_material': 'PLA'})

    def test_material_type_mismatch_has_explicit_human_override(self):
        s = state(True);s['faults'][0]['required_material'] = 'CPE';pid = self.prompt(s)['prompt_id']
        self.assertTrue(self.prompt(s)['can_acknowledge'])
        with self.assertRaisesRegex(ValueError, 'MATERIAL TYPE MISMATCH'):
            p.plan_prompt(s, pid, {'material_is_loaded': True, 'loaded_material': 'PLA'})
        plan = p.plan_prompt(s, pid, {'material_is_loaded': True, 'loaded_material': 'PLA', 'allow_material_type_mismatch': True})
        self.assertTrue(plan['prompt']['material_type_override'])
        self.assertIn('CPE', plan['prompt']['mismatch_warning'])
        self.assertIn('PLA', plan['prompt']['mismatch_warning'])

    def test_operator_can_correct_wrong_printer_material_report(self):
        s = state(True);s['faults'][0]['loaded_material'] = 'ABS';pid = self.prompt(s)['prompt_id']
        plan = p.plan_prompt(s, pid, {'material_is_loaded': True, 'loaded_material': 'PLA', 'allow_material_type_mismatch': True})
        self.assertEqual(plan['prompt']['confirmed_loaded_material'], 'PLA')
        self.assertIn('ABS', plan['prompt']['mismatch_warning'])

    def test_no_generic_error_clear_or_ambiguous_material_warning(self):
        for mutate in (
            lambda s:s['faults'].append({'level': 3, 'code': 99, 'uuid': 'other'}),
            lambda s:s['faults'].append({'level': 3, 'code': 25, 'uuid': 'critical-material'}),
            lambda s:s['faults'].append(dict(s['faults'][0], uuid='duplicate')),
            lambda s:s['faults'][0].update(position=None),
            lambda s:s['faults'][0].update(position=True),
            lambda s:s.update(firmware='unknown'),
            lambda s:s['procedures'].update(PRE_PRINT_SETUP='HEATUP'),
        ):
            s = state(True);mutate(s)
            self.assertFalse(self.prompt(s)['can_acknowledge'])
        s = state(True);s['faults'][0]['level'] = 3
        self.assertEqual(p.inspect_prompts(s)['prompts'], [])

    def test_missing_job_cannot_be_acknowledged(self):
        for s in (state(), state(True)):
            s['job_uuid'] = None
            self.assertEqual(p.inspect_prompts(s)['prompts'], [])

    def test_stale_state_and_last_moment_replacement_do_not_write(self):
        s = state();pid = self.prompt(s)['prompt_id'];changed = dict(s, job_uuid='job-b');sent = []
        for reads in ([changed], [s, changed]):
            iterator = iter(reads)
            with self.assertRaisesRegex(ValueError, 'changed'):
                p.acknowledge_prompt(lambda:next(iterator), sent.append, pid, {'bed_is_clear': True}, p.fingerprint(s))
        self.assertEqual(sent, [])

    def test_positive_bed_clear_verifies_prompt_disappeared(self):
        s = state();pid = self.prompt(s)['prompt_id'];reads = iter([s, s, dict(s, job_state='none', procedures={})]);sent = []
        result = p.acknowledge_prompt(lambda:next(reads), lambda command:sent.append(command) or True, pid, {'bed_is_clear': True}, p.fingerprint(s))
        self.assertTrue(result['acknowledged'])
        self.assertEqual(sent, [{'method': 'messageProcedure', 'procedure': 'PRINT', 'message': 'PRINTER_CLEANED'}])

    def test_material_ack_preserves_unrelated_information(self):
        s = state(True);s['faults'].append({'level': 6, 'code': 80, 'uuid': 'info'});pid = self.prompt(s)['prompt_id']
        reads = iter([s, s, dict(s, faults=[s['faults'][1]])]);sent = []
        result = p.acknowledge_prompt(lambda:next(reads), lambda command:sent.append(command) or True, pid,
                                     {'material_is_loaded': True, 'loaded_material': 'PLA'}, p.fingerprint(s))
        self.assertTrue(result['acknowledged']);self.assertEqual(sent[0]['code'], 25)

    def test_pending_or_rejected_response_is_not_retried(self):
        s = state();pid = self.prompt(s)['prompt_id'];sent = []
        result = p.acknowledge_prompt(lambda:s, lambda c:sent.append(c) or True, pid, {'bed_is_clear': True}, p.fingerprint(s))
        self.assertFalse(result['acknowledged']);self.assertTrue(result['still_pending']);self.assertEqual(len(sent), 1)
        with self.assertRaisesRegex(ValueError, 'rejected'):
            p.acknowledge_prompt(lambda:s, lambda c:False, pid, {'bed_is_clear': True}, p.fingerprint(s))


if __name__ == '__main__':unittest.main()
