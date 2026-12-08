"""Configuration discovery never opens SSH or reads printer credentials."""
import importlib.util,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('ultituner_config',ROOT/'scripts/ultituner_bridge.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)

class ConfigurationDiscoveryTest(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.home=Path(self.tmp.name).resolve()
  p=patch.dict(os.environ,{},clear=True);p.start();self.addCleanup(p.stop)
  p=patch.object(Path,'home',return_value=self.home);p.start();self.addCleanup(p.stop)
 def config(self,path):
  path.parent.mkdir(parents=True,exist_ok=True);path.write_text('{}');return path
 def resolve(self,platform):
  with patch.object(sys,'platform',platform):return helper.resolve_config_path()
 def test_linux_uses_xdg_config_not_data_or_appdata(self):
  os.environ.update(XDG_CONFIG_HOME=str(self.home/'config'),XDG_DATA_HOME=str(self.home/'data'),APPDATA=str(self.home/'windows'))
  expected=self.config(self.home/'config/cura/5.14/ultituner-mcp.json')
  self.config(self.home/'data/cura/5.14/ultituner-mcp.json')
  self.config(self.home/'windows/cura/5.14/ultituner-mcp.json')
  self.assertEqual(self.resolve('linux'),expected)
 def test_linux_home_default_and_relative_xdg(self):
  expected=self.config(self.home/'.config/cura/5.14/ultituner-mcp.json')
  self.assertEqual(self.resolve('linux'),expected)
  os.environ['XDG_CONFIG_HOME']='relative-config'
  self.assertEqual(self.resolve('linux'),expected)
 def test_macos_uses_application_support(self):
  expected=self.config(self.home/'Library/Application Support/cura/5.14/ultituner-mcp.json')
  self.assertEqual(self.resolve('darwin'),expected)
 def test_windows_appdata_and_home_default(self):
  expected=self.config(self.home/'roaming/cura/5.14/ultituner-mcp.json')
  os.environ['APPDATA']=str(self.home/'roaming')
  self.assertEqual(self.resolve('win32'),expected)
  del os.environ['APPDATA']
  expected=self.config(self.home/'AppData/Roaming/cura/5.14/ultituner-mcp.json')
  self.assertEqual(self.resolve('win32'),expected)
 def test_explicit_config_has_priority_on_every_platform(self):
  expected=self.config(self.home/'private/transport.json')
  os.environ.update(CURA_ULTITUNER_CONFIG=str(expected),CURA_MCP_BRIDGE_CONNECTION_PATH='relative.json',CURA_MCP_CURA_VERSION='invalid')
  for platform in ('linux','darwin','win32'):self.assertEqual(self.resolve(platform),expected)
 def test_missing_or_relative_explicit_config_never_falls_back(self):
  self.config(self.home/'.config/cura/5.14/ultituner-mcp.json')
  for value in ('relative.json',str(self.home/'missing.json'),str(self.home)):
   os.environ['CURA_ULTITUNER_CONFIG']=value
   with self.assertRaisesRegex(RuntimeError,'CURA_ULTITUNER_CONFIG'):self.resolve('linux')
 def test_custom_connection_folder_is_used_without_reading_connection(self):
  os.environ['CURA_MCP_BRIDGE_CONNECTION_PATH']=str(self.home/'portable/connection.json')
  expected=self.config(self.home/'portable/ultituner-mcp.json')
  self.assertEqual(self.resolve('linux'),expected)
  expected.unlink();self.config(self.home/'.config/cura/5.14/ultituner-mcp.json')
  with self.assertRaisesRegex(RuntimeError,'not installed'):self.resolve('linux')
 def test_explicit_version_does_not_use_another_profile(self):
  os.environ['CURA_MCP_CURA_VERSION']='5.13'
  self.config(self.home/'.config/cura/5.14/ultituner-mcp.json')
  with self.assertRaisesRegex(RuntimeError,'not installed'):self.resolve('linux')
  expected=self.config(self.home/'.config/cura/5.13/ultituner-mcp.json')
  self.assertEqual(self.resolve('linux'),expected)
 def test_legacy_default_order_is_retained(self):
  old=self.config(self.home/'.config/cura/5.13/ultituner-mcp.json')
  self.assertEqual(self.resolve('linux'),old)
  new=self.config(self.home/'.config/cura/5.14/ultituner-mcp.json')
  self.assertEqual(self.resolve('linux'),new)
 def test_invalid_version_and_missing_configuration_fail_clearly(self):
  for value in ('../5.14','5.14.0','latest'):
   os.environ['CURA_MCP_CURA_VERSION']=value
   with self.assertRaisesRegex(RuntimeError,'major.minor'):self.resolve('linux')
  del os.environ['CURA_MCP_CURA_VERSION']
  with self.assertRaisesRegex(RuntimeError,'not installed'):self.resolve('linux')
 def test_directory_at_preferred_filename_is_rejected(self):
  (self.home/'.config/cura/5.14/ultituner-mcp.json').mkdir(parents=True)
  self.config(self.home/'.config/cura/5.13/ultituner-mcp.json')
  with self.assertRaisesRegex(RuntimeError,'not a file'):self.resolve('linux')
 def test_project_working_directory_is_never_searched(self):
  project=self.home/'project';self.config(project/'ultituner-mcp.json')
  previous=Path.cwd()
  try:
   os.chdir(project)
   with self.assertRaisesRegex(RuntimeError,'not installed'):self.resolve('linux')
  finally:os.chdir(previous)

if __name__=='__main__':unittest.main()
