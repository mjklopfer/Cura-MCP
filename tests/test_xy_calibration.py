import unittest
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
import xy_calibration as xy


def state(step=None):
    return dict(identity='pair', ready=step is None, pattern=11, blockers=[],
                procedures={xy.WIZARD:step} if step else {}, step=step,
                indexes=dict(x=0,y=0), stored_mm=dict(x=0,y=0),active_mm=dict(x=0,y=0))


START = dict(action='start', bed_is_clear=True, both_materials_loaded=True)
APPLY = dict(action='apply', x=-1.5, y=2)


class XYTests(unittest.TestCase):
    def setUp(self):
        self.current = state()
        self.sent = []

    def run_action(self, args, change=lambda:None, save=True):
        def send(message):
            self.sent.append(message)
            s = self.current
            if message.startswith('USER_INPUT'):
                key = s['step'][0].lower()
                s['indexes'][key] = v = float(message.split()[1])
                s['active_mm'][key] = xy.mm(v)
                if save:
                    s['stored_mm'][key] = xy.mm(v)
            s['step'] = {'START':'PRINT','ABORT':None}.get(message,xy.NEXT.get(s['step']))
            s['procedures'] = {xy.WIZARD:s['step']} if s['step'] else {}
            return True
        fp = xy.fingerprint_xy(self.current)
        change()
        return xy.execute(lambda:copy.deepcopy(self.current),send,args,fp,True,lambda _:None)

    def test_sequence(self):
        self.assertTrue(self.run_action(START)['transition_verified'])
        self.current = state(xy.REMOVE)
        self.run_action(dict(action='removed', glass_removed=True))
        self.run_action(dict(action='on_sheet', glass_on_sheet=True))
        self.assertTrue(self.run_action(APPLY)['saved_verified'])
        self.assertEqual(self.sent,['START','CONTINUE','CONTINUE','USER_INPUT -1.5','USER_INPUT 2.0'])
        self.assertTrue(self.run_action(dict(APPLY,action='finish',clean_glass_installed=True))['saved_verified'])

    def test_exact_native_range(self):
        for n in range(-40,41):
            self.assertAlmostEqual(xy.mm(n/2),n*1.5/41)
        for value in (20.5,-21,0.1,'2',True,None,float('nan'),float('inf')):
            with self.assertRaises(ValueError):
                xy.mm(value)

    def test_no_motion(self):
        for s in (state('PRINT'),dict(state(),blockers=['queue']),dict(state(),identity=None),
                  dict(state(),ready=False),dict(state(),procedures={'OTHER':'WAIT'})):
            self.current=s
            with self.assertRaises(ValueError):
                self.run_action(START)
        for args in (dict(START,bed_is_clear=False),dict(START,both_materials_loaded=1),
                     dict(START,raw='CONTINUE'),APPLY,dict(action='abort')):
            with self.assertRaises(ValueError):
                xy.review(state(),args,True)
        with self.assertRaises(ValueError):
            xy.review(state(),START,False)
        self.assertFalse(self.sent)

    def test_no_sheet_before_cooldown(self):
        for step in ('PRINT','WAIT_SAFE_BED_TEMPERATURE',xy.REMOVE):
            self.current=state(step)
            with self.assertRaises(ValueError):
                self.run_action(dict(action='on_sheet',glass_on_sheet=True))
        self.assertFalse(self.sent)

    def test_stale_pair_and_run(self):
        for key in ('pattern','identity'):
            self.current=state('X_OFFSET')
            with self.assertRaises(ValueError):
                self.run_action(APPLY,lambda:self.current.update({key:'changed'}))
        self.assertFalse(self.sent)

    def test_missing_persistence_stops_before_y(self):
        self.current=state('X_OFFSET')
        self.assertFalse(self.run_action(APPLY,save=False)['saved_verified'])
        with self.assertRaises(ValueError):
            self.run_action(APPLY)
        self.assertEqual(self.sent,['USER_INPUT -1.5'])
        self.current['stored_mm']['x']=xy.mm(-1.5)
        self.assertTrue(self.run_action(APPLY)['saved_verified'])
        self.assertEqual(self.sent[-1],'USER_INPUT 2.0')

    def test_final_mismatch_and_abort(self):
        self.current=state('X_OFFSET')
        self.assertTrue(self.run_action(dict(action='abort'))['transition_verified'])
        self.current=state(xy.FINAL)
        for a in (dict(action='abort'),dict(APPLY,action='finish',clean_glass_installed=True)):
            with self.assertRaises(ValueError):
                self.run_action(a)
        self.assertEqual(self.sent,['ABORT'])
