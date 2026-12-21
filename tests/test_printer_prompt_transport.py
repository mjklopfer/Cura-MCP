"""Exercise the actual printer-side adapter with fake native services, never a printer."""
import copy
import io
import json
from pathlib import Path
import sys
import types
import unittest
import urllib.error
from unittest.mock import patch
from test_printer_prompts import p, state

ROOT = Path(__file__).parents[1]
SOURCE = (ROOT/'scripts/printer_prompt_policy.py').read_text() + '\n' + (ROOT/'scripts/printer_prompt_remote.py').read_text()


def run(request, initial):
    current = copy.deepcopy(initial);calls = []
    class Printer:
        def getActiveProcedures(self):return list(current['procedures'].items())
        def messageProcedure(self, procedure, message):
            calls.append(('messageProcedure', procedure, message))
            current.update(job_state='none', procedures={})
            return True
    class Faults:
        def getAllFaults(self):
            return [(f['level'],f['code'],'fixture',
                     {'display_hotend_nr':f.get('position'), 'material_type_selected':f.get('loaded_material',''),
                      'material_type_print':f.get('required_material','')},f['uuid'],f.get('timestamp',0),
                     'NEVER_DESERIALIZE_THIS_EXCEPTION') for f in current['faults']]
        def clear(self, level, code):
            calls.append(('clear', level, code))
            current['faults'] = [f for f in current['faults'] if (f['level'],f['code']) != (level,code)]
    printer,faults = Printer(),Faults()
    bus = types.SimpleNamespace(get_object=lambda service,path:printer if service=='nl.ultimaker.printer' else faults)
    fake_dbus = types.SimpleNamespace(SystemBus=lambda:bus, Interface=lambda obj,interface:obj,Byte=int,UInt16=int)
    class Response(io.BytesIO):
        def __enter__(self):return self
        def __exit__(self,*args):self.close()
    def urlopen(url,timeout):
        if url == 'http://127.0.0.1/cluster-api/v1/printers/':
            rows = current['cluster']
            if isinstance(rows, Exception):
                raise rows
            return Response(json.dumps(rows).encode())
        assert url.startswith('http://127.0.0.1/api/v1/')
        if url.endswith('/print_job') and current.get('missing_job'):
            raise urllib.error.HTTPError(url,404,'No job',{},None)
        if url.endswith('/print_job'):data={'uuid':current['job_uuid'],'state':current['job_state'],'name':current['job_name']}
        elif url.endswith('/system/firmware'):data=current['firmware']
        elif url.endswith('/printer/status'):data=current['printer_state']
        else:raise AssertionError('Unexpected endpoint')
        return Response(json.dumps(data).encode())
    output = io.StringIO()
    with patch.dict(sys.modules, dbus=fake_dbus), patch('urllib.request.urlopen',side_effect=urlopen), patch('sys.stdout',output):
        exec(compile(SOURCE,'printer_prompt_remote','exec'),{'request':request})
    return json.loads(output.getvalue()),calls


class PromptAdapterTest(unittest.TestCase):
    def test_short_version_requires_unique_supported_local_host(self):
        host = dict(is_host=True, machine_variant='Ultimaker S5',
                    firmware_version=p.SUPPORTED_FIRMWARE, firmware_update_status='up_to_date')
        short = p.SUPPORTED_FIRMWARE.rsplit('.', 1)[0]
        initial = dict(state(), firmware=short)
        for rows in ([], {}, [None], [host, host], [dict(host, is_host=False)],
                     [dict(host, machine_variant='Other')], [dict(host, firmware_version=short + '.1')],
                     [dict(host, firmware_update_status='updating')], TimeoutError(), ValueError()):
            with self.subTest(rows=rows):
                result, calls = run({'operation':'inspect_prompts'}, dict(initial, cluster=rows))
                self.assertFalse(result['firmware_supported'])
                self.assertFalse(result['prompts'][0]['can_acknowledge'])
                self.assertEqual(calls, [])
        initial['cluster'] = [dict(host, is_host=False), host]
        result, calls = run({'operation':'inspect_prompts'}, initial)
        self.assertTrue(result['prompts'][0]['can_acknowledge'])
        self.assertEqual(calls, [])
        request = dict(operation='plan_prompt', prompt_id=result['prompts'][0]['prompt_id'],
                       values={'bed_is_clear':True})
        plan, _ = run(request, initial)
        apply = dict(request, operation='acknowledge_prompt', fingerprint=plan['fingerprint'])
        with self.assertRaises(ValueError):
            run(apply, dict(initial, cluster=[]))
        result, calls = run(apply, initial)
        self.assertTrue(result['acknowledged'])
        self.assertEqual(calls, [('messageProcedure','PRINT','PRINTER_CLEANED')])

    def test_missing_job_only_normal_while_idle(self):
        initial = dict(state(), missing_job=True, printer_state='idle', procedures={})
        result, calls = run({'operation':'inspect_prompts'}, initial)
        self.assertEqual(result['prompts'], [])
        self.assertEqual(calls, [])
        with self.assertRaises(urllib.error.HTTPError):
            run({'operation':'inspect_prompts'}, dict(initial, printer_state='printing'))

    def test_inspect_never_sends_native_action(self):
        result,calls = run({'operation':'inspect_prompts'},state())
        self.assertEqual(result['prompts'][0]['kind'],'bed_clear');self.assertEqual(calls,[])

    def test_legacy_clear_bed_uses_verified_step_not_abort_fallback(self):
        initial = state()
        result,calls = run({'operation':'apply','action':'clear_bed','values':{'bed_is_clear':True},
                            'fingerprint':p.fingerprint(initial)},initial)
        self.assertTrue(result['acknowledged'])
        self.assertEqual(calls,[('messageProcedure','PRINT','PRINTER_CLEANED')])

    def test_material_override_calls_only_targeted_native_clear(self):
        initial = state(True);initial['faults'][0]['required_material'] = 'ABS'
        prompt = p.inspect_prompts(initial)['prompts'][0]
        result,calls = run({'operation':'acknowledge_prompt','prompt_id':prompt['prompt_id'],
                           'values':{'material_is_loaded':True,'loaded_material':'PLA','allow_material_type_mismatch':True},
                           'fingerprint':p.fingerprint(initial)},initial)
        self.assertTrue(result['acknowledged']);self.assertEqual(calls,[('clear',4,25)])
        self.assertTrue(result['approved_prompt']['material_type_override'])

    def test_preprint_is_not_a_cleanup_acknowledgement(self):
        initial = state();initial['job_state'] = 'pre_print'
        with self.assertRaisesRegex(ValueError,'No recognized bed-clear prompt'):
            run({'operation':'plan','action':'clear_bed','values':{'bed_is_clear':True}},initial)


if __name__ == '__main__':unittest.main()
