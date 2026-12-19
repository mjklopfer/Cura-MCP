import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('toolpath_snapshot',ROOT/'cura_plugin/CuraMcpBridge/toolpath_snapshot.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class ToolpathRangeTests(unittest.TestCase):
    def test_extruder_palette_is_explicit_and_complete(self):
        p={'color_scheme':'extruder','extruder_colors':['#FF0000','#008000']}
        result=module.color_context(p,{0,1})
        self.assertEqual(result['deposited_extruder_indices'],[0,1])
        self.assertEqual(result['color_source'],'operator_supplied')
        self.assertFalse(result['physical_filament_verified'])
        self.assertEqual(module.rgba('#FF0000'),[1,0,0,1])
        with self.assertRaises(ValueError):module.color_context({'color_scheme':'extruder','extruder_colors':['#FF0000']},{0,1})

    def test_uniform_tone_is_separate_from_filament_identity(self):
        p=module.color_context({'color_scheme':'uniform'},{0,1})
        self.assertEqual(p['uniform_color'],'#B0B0B0')
        self.assertEqual(p['color_source'],'uniform_reference')
        self.assertIsNone(p['extruder_colors'])

    def test_default_display_colors_are_not_reported_as_actual_filament(self):
        p=module.color_context({'color_scheme':'extruder'},{0,1})
        self.assertEqual(p['color_source'],'Cura_display')
        self.assertIsNone(p['extruder_colors'])
        self.assertFalse(p['physical_filament_verified'])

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
