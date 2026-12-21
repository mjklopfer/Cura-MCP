"""Run the composed SSH payload entirely in memory with fake S5 services."""
import io
import json
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).parents[1] / 'scripts'
SOURCE = '\n'.join((ROOT/n).read_text() for n in (
    'xy_calibration.py','xy_remote.py','printer_prompt_policy.py','printer_prompt_remote.py'))
WIZARD = 'CALIBRATE_XY_AXIS_WIZARD'


class RemoteTest(unittest.TestCase):
    def setUp(self):
        self.step = None
        self.calls = []
        self.queue = []
        self.indexes = dict(X=0.5,Y=-0.5)
        self.saved = True
        self.bed = 30
        self.host = dict(is_host=True,uuid='fixture',machine_variant='Ultimaker S5',status='idle',
                         firmware_version='9.0.3' + '.0',firmware_update_status='up_to_date',
                         enabled=True,build_plate={'type':'glass'},material_station={'status':'unavailable'},
                         configuration=[dict(extruder_index=i,print_core_id='AA 0.4',
                                             material=dict(guid='PLA',material='PLA')) for i in range(2)])

    def invoke(self,operation,values,fp=None):
        def start(key,params):
            self.calls.append((key,params))
            self.step='PRINT'
            return True
        def message(key,value):
            self.calls.append((key,value))
            self.indexes[self.step[0]]=float(value.split()[1])
            self.step='Y_OFFSET' if self.step=='X_OFFSET' else 'XY_OFFSET_CALIBRATED'
            return True
        def offsets():
            return {a.lower():v*3/41 for a,v in self.indexes.items()}
        def get(url,timeout):
            if url.endswith('printers/'):data=[self.host]
            elif url.endswith('queued'):data=self.queue
            elif url.endswith('printing'):data=[]
            elif url.endswith('firmware'):data='9.0.3'
            elif url.endswith('temperature'):data={'current':self.bed}
            elif '/extruders/' in url:
                data=dict(hotend=dict(id='AA 0.4',serial=url[-1]+'tag',offset=offsets()),
                          active_material=dict(guid='PLA'))
            elif url.endswith('status'):data='idle'
            else:raise AssertionError(url)
            return io.BytesIO(json.dumps(data).encode())
        def read(path):
            if path.name=='boot_id':return 'boot'
            pair='0tag-1tag-1' if self.saved else '1tag-0tag-1'
            return json.dumps({'NOZZLE_OFFSET':{pair:{a+'_offset_PROPERTY':{'value':v} for a,v in offsets().items()}}})
        service=types.SimpleNamespace(getActiveProcedures=lambda:[(WIZARD,self.step)] if self.step else [],
            getAvailableProcedures=lambda:[(WIZARD,True)],getXyOffsetIndexes=lambda:self.indexes,
            getAllFaults=lambda:[],startProcedure=start,messageProcedure=message)
        dbus=types.SimpleNamespace(SystemBus=lambda:types.SimpleNamespace(get_object=lambda *a:service),
            Interface=lambda o,*a:o,Dictionary=lambda obj,signature:obj)
        lock=types.SimpleNamespace(flock=lambda *a:None,LOCK_EX=1,LOCK_NB=2)
        output=io.StringIO()
        with patch.dict(sys.modules,dbus=dbus,fcntl=lock), patch('urllib.request.urlopen',side_effect=get), \
             patch.object(Path,'read_text',read),patch.object(Path,'is_file',return_value=False), \
             patch('os.open',return_value=9999),patch('os.close'),patch('time.sleep'),patch('sys.stdout',output):
            exec(SOURCE,{'request':dict(operation=operation,values=values,fingerprint=fp)})
        return json.loads(output.getvalue())

    def test_read_and_apply(self):
        args=dict(action='apply',x=-1,y=2.5)
        self.step='X_OFFSET'
        plan=self.invoke('xy_plan',args)
        self.assertFalse(self.calls)
        result=self.invoke('xy_execute',args,plan['fingerprint'])
        self.assertEqual(self.calls,[(WIZARD,'USER_INPUT -1.0'),(WIZARD,'USER_INPUT 2.5')])
        self.assertTrue(result['saved_verified'])
        self.saved=False
        self.assertFalse(self.invoke('xy_status',dict(x=-1,y=2.5))['saved_verified'])

    def test_queue_race(self):
        args=dict(action='start',bed_is_clear=True,both_materials_loaded=True)
        plan=self.invoke('xy_plan',args)
        self.queue.append('new')
        with self.assertRaises(ValueError):
            self.invoke('xy_execute',args,plan['fingerprint'])
        self.assertEqual(self.calls,[])
        self.queue.clear()
        self.invoke('xy_execute',args,plan['fingerprint'])
        self.assertEqual(self.calls,[(WIZARD,{})])

    def test_cooldown(self):
        self.step='REMOVE_GLASS_PLATE'
        self.bed=51
        with self.assertRaises(ValueError):
            self.invoke('xy_plan',dict(action='removed',glass_removed=True))
        self.assertFalse(self.calls)
