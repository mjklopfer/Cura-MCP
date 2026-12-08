import ast, sys, types, unittest
from pathlib import Path
class RuntimeIdentityTest(unittest.TestCase):
    def test_reports_loaded_version_without_application_access(self):
        source=Path(__file__).resolve().parents[1]/'cura_plugin/CuraMcpBridge/CuraMcpBridge.py'
        tree=ast.parse(source.read_text());cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='CuraMcpBridge')
        fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_runtime_identity');fn.decorator_list=[]
        fake=types.ModuleType('cura.CuraVersion');fake.CuraVersion='5.14.0'
        old=sys.modules.get('cura.CuraVersion');sys.modules['cura.CuraVersion']=fake
        import os
        ns={'os':os,'sys':sys,'Resources':types.SimpleNamespace(getConfigStoragePath=lambda:'/config/5.14')}
        try:
            exec(compile(ast.Module(body=[fn],type_ignores=[]),str(source),'exec'),ns)
            result=ns['_runtime_identity']()
            self.assertEqual(result['cura_version'],'5.14.0');self.assertEqual(result['process_id'],os.getpid())
            self.assertEqual(result['executable_path'],sys.executable)
        finally:
            if old is None:sys.modules.pop('cura.CuraVersion',None)
            else:sys.modules['cura.CuraVersion']=old

class CommandDeadlineTest(unittest.TestCase):
    def test_only_native_ufp_export_gets_a_longer_bounded_deadline(self):
        source = (Path(__file__).resolve().parents[1] / "cura_plugin/CuraMcpBridge/CuraMcpBridge.py").read_text()
        tree = ast.parse(source)
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "CuraMcpBridge")
        fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "_command_timeout")
        fn.decorator_list = []
        namespace = {}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), "timeout", "exec"), namespace)
        self.assertEqual(namespace["_command_timeout"]("export_ufp"), 45)
        for action in ("slice", "inspect", "set_settings", "save_project"):
            self.assertEqual(namespace["_command_timeout"](action), 6)
