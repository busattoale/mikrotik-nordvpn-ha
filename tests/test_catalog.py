import importlib.util, pathlib, unittest, io, contextlib, json
from unittest.mock import patch
p=pathlib.Path(__file__).resolve().parents[1]/'homeassistant/scripts/nordvpn_catalog.py'
spec=importlib.util.spec_from_file_location('catalog',p); c=importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
class CatalogTests(unittest.TestCase):
 def run_cli(self,args):
  b=io.StringIO()
  with patch.object(c.sys,'argv',['catalog']+args),contextlib.redirect_stdout(b): code=c.main()
  return code,json.loads(b.getvalue())
 def test_invalid_active(self):
  code,data=self.run_cli(['active','0']); self.assertEqual(code,0); self.assertFalse(data['ok'])
 def test_countries(self):
  with patch.object(c,'fetch_json',return_value=[{'id':1,'name':'Example','code':'EX'}]):
   code,data=self.run_cli(['countries']); self.assertEqual(code,0); self.assertTrue(data['ok']); self.assertEqual(data['count'],1)
 def test_network_failure(self):
  with patch.object(c,'fetch_json',side_effect=TimeoutError('timeout')):
   code,data=self.run_cli(['countries']); self.assertEqual(code,0); self.assertFalse(data['ok'])
if __name__=='__main__': unittest.main()
