import importlib.util
from pathlib import Path
import tempfile
import unittest
import zipfile

spec=importlib.util.spec_from_file_location('project_review',Path(__file__).parents[1]/'scripts/project_review.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)


class ProjectReviewTest(unittest.TestCase):
    def test_explicit_values_precedence_and_expressions_are_read_without_execution(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'sample.3mf'
            with zipfile.ZipFile(path,'w') as z:
                z.writestr('Cura/m.global.cfg','[general]\nname=Sample\n[metadata]\ntype=machine\n[containers]\n0=user\n3=quality\n7=sample_printer\n')
                z.writestr('Cura/user.inst.cfg','[general]\nname=User overrides\n[values]\nsupport_enable=False\nlayer_height=0.08\n')
                z.writestr('Cura/quality.inst.cfg','[general]\nname=Quality\n[values]\nsupport_enable=True\ntop_layers==layer_height * 10\n')
                z.writestr('3D/large-mesh.model',b'unparsed geometry')
            result=p.inspect_project(path)
            settings=result['scopes'][0]['settings']
            self.assertEqual(settings['support_enable']['project_value'],'False')
            self.assertTrue(settings['top_layers']['expression'])
            self.assertEqual(len(result['sha256']),64)
            self.assertEqual(settings['layer_height']['source'],'User overrides')

    def test_ambiguous_or_oversize_configuration_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'sample.3mf'
            for entries in ([('Cura/x.inst.cfg','[values]\nx=1'),('Cura/nested/x.inst.cfg','[values]\nx=2')],
                            [('Cura/x.inst.cfg','x'*(1024*1024+1))],
                            [('Cura/../x.inst.cfg','[values]\nx=1')]):
                with zipfile.ZipFile(path,'w') as z:
                    for name,content in entries:z.writestr(name,content)
                with self.assertRaises(ValueError):p.inspect_project(path)

    def test_geometry_only_archive_is_not_claimed_as_a_native_configuration(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'sample.3mf'
            with zipfile.ZipFile(path,'w') as z:z.writestr('3D/model.model','mesh')
            with self.assertRaisesRegex(ValueError,'No native Cura'):p.inspect_project(path)
