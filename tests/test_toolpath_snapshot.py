import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('toolpath_snapshot',ROOT/'cura_plugin/CuraMcpBridge/toolpath_snapshot.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class ToolpathRangeTests(unittest.TestCase):
    def test_inclusive_top_and_partial_range_use_exact_index_offsets(self):
        counts={2:12,0:4,1:8}
        self.assertEqual(module.layer_range(counts),(0,24,0,2))
        self.assertEqual(module.layer_range(counts,1,1),(4,12,1,1))
        self.assertEqual(module.layer_range(counts,0,0),(0,4,0,0))
        self.assertEqual(counts,{2:12,0:4,1:8})

    def test_raft_markers_are_preserved_not_clamped(self):
        self.assertEqual(module.layer_range({-2:4,-1:6,0:8},None,-1),(0,10,-2,-1))

    def test_missing_or_reversed_layer_ranges_fail_without_guessing(self):
        for counts,lo,hi in [({},None,None),({0:4},0,1),({0:4,1:8},1,0)]:
            with self.assertRaises(ValueError):module.layer_range(counts,lo,hi)

    def test_all_deposition_helpers_have_distinct_feature_labels(self):
        self.assertEqual(module.FEATURES[4],'support')
        self.assertEqual(module.FEATURES[7],'support_infill')
        self.assertEqual(module.FEATURES[10],'support_interface')
        self.assertEqual(module.FEATURES[5],'adhesion')
        self.assertEqual(module.FEATURES[11],'prime_tower')
        for travel in (0,8,9,12,13,14):self.assertNotIn(travel,module.FEATURES)


if __name__=='__main__':unittest.main()
