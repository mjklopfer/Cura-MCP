import importlib.util
import io
import json
from pathlib import Path
import runpy
import sys
import types
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

SCRIPT=Path(__file__).resolve().parents[1]/'scripts/printer_progress_remote.py'
spec=importlib.util.spec_from_file_location('progress_remote',SCRIPT)
progress=importlib.util.module_from_spec(spec);spec.loader.exec_module(progress)
JOB={'uuid':'fixture-job','name':'sample','state':'printing'}
META={'uuid':'fixture-job','first_layer':0,'layer_nr':12,'layer_total':537,
      'active_step':'PRINTING','progress':.03,'time_elapsed':100,'time_total':4000,'time_remaining':3900}


class NativeProgressTests(unittest.TestCase):
    def test_native_marker_maps_to_zero_based_preview_without_percent_conversion(self):
        result=progress.progress_payload(JOB,META,JOB,{'x':10,'y':20,'z':1.16},'now')
        self.assertTrue(result['layer_values_available'])
        self.assertEqual(result['cura_preview_layer'],12)
        self.assertEqual(result['layer_number_display'],13)
        self.assertEqual(result['reported_position_mm']['z'],1.16)

    def test_changed_job_and_stale_native_metadata_are_not_used(self):
        for after,meta in [({**JOB,'uuid':'replacement'},META),(JOB,{**META,'uuid':'old'})]:
            result=progress.progress_payload(JOB,meta,after,None,'now')
            self.assertFalse(result['layer_values_available'])
            self.assertIsNone(result['cura_preview_layer'])

    def test_idle_missing_initialization_and_bad_numbers_never_guess_layer(self):
        self.assertFalse(progress.progress_payload(None,None,None,None,'now')['layer_values_available'])
        for delta in [{'layer_nr':-1},{'layer_total':0},{'layer_nr':True},{'first_layer':None},
                      {'layer_nr':float('nan')},{'layer_nr':537}]:
            self.assertFalse(progress.progress_payload(JOB,{**META,**delta},JOB,None,'now')['layer_values_available'])

    def test_raft_marker_is_preserved_but_not_blindly_used_as_preview_index(self):
        result=progress.progress_payload(JOB,{**META,'first_layer':-4,'layer_nr':-2},JOB,None,'now')
        self.assertTrue(result['layer_values_available'])
        self.assertEqual(result['layer_nr'],-2)
        self.assertIsNone(result['cura_preview_layer'])

    def test_invalid_optional_position_and_timing_do_not_destroy_valid_layer(self):
        result=progress.progress_payload(JOB,{**META,'progress':float('inf')},JOB,{'x':True,'y':0,'z':0},'now')
        self.assertTrue(result['layer_values_available'])
        self.assertIsNone(result['progress'])
        self.assertNotIn('reported_position_mm',result)

    def test_remote_driver_reads_only_whitelisted_sources(self):
        calls=[]
        class Reader:
            def __init__(self,value):self.value=value
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self,size):return json.dumps(self.value).encode()
        def urlopen(url,timeout):
            calls.append(('GET',url))
            return Reader({'x':1,'y':2,'z':3} if url.endswith('/position') else JOB)
        class Printer:
            def getProcedureMetaData(self,key,**kwargs):calls.append(('DBUS',key));return META
        bus=types.SimpleNamespace(get_object=lambda *a,**k:object())
        dbus=types.SimpleNamespace(SystemBus=lambda:bus,Interface=lambda *a:Printer(),DBusException=RuntimeError)
        output=io.StringIO()
        with patch.dict(sys.modules,{'dbus':dbus}),patch('urllib.request.urlopen',urlopen),patch('signal.alarm',create=True),redirect_stdout(output):
            runpy.run_path(str(SCRIPT),run_name='__main__',init_globals={'request':{'operation':'inspect_progress'}})
        result=json.loads(output.getvalue())
        self.assertEqual(result['cura_preview_layer'],12)
        self.assertEqual(sum(c[0]=='GET' for c in calls),3)
        self.assertEqual([c for c in calls if c[0]=='DBUS'],[('DBUS','PRINT')])

    def test_nonfixed_remote_operation_is_rejected(self):
        for request in [{'operation':'write'},{'operation':'inspect_progress','action':'clear_bed'}]:
            with self.assertRaises(ValueError):progress.main(request)


if __name__=='__main__':unittest.main()
