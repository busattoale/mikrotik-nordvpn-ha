import json, pathlib, tempfile, unittest, subprocess, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
class RenderTests(unittest.TestCase):
 def test_custom(self):
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t); c=json.loads((ROOT/'config.example.json').read_text()); c['routeros'].update(country_id=228,country_code='GB',country_name='United Kingdom'); c['routeros'].update(country_id=228,country_code='GB',country_name='United Kingdom',wg_interface='wg-test',routing_table='vpn-test'); (p/'config.json').write_text(json.dumps(c)); subprocess.run([sys.executable,str(ROOT/'tools/render_ha.py'),str(p/'config.json'),str(p/'out')],check=True); s=(p/'out/routeros/scripts.rsc').read_text(); self.assertNotIn('@@',s); self.assertIn('countryCode=GB',s); self.assertIn('interface=wg-test',s); self.assertIn('table=vpn-test',s); self.assertIn('countryId=228',s); self.assertNotIn('wg-vpn',s); self.assertEqual((p/'out/routeros/schedulers.rsc').read_text().count('disabled=yes'),4)

 def test_refresh(self):
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t); c=json.loads((ROOT/'config.example.json').read_text()); c['routeros'].update(country_id=228,country_code='GB',country_name='United Kingdom'); c['active_server_refresh_seconds']=3600; (p/'config.json').write_text(json.dumps(c)); subprocess.run([sys.executable,str(ROOT/'tools/render_ha.py'),str(p/'config.json'),str(p/'out')],check=True); self.assertIn('scan_interval: 3600',(p/'out/homeassistant/packages/nordvpn.yaml').read_text())

 def test_kill_switch_examples(self):
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t); c=json.loads((ROOT/'config.example.json').read_text()); c['routeros'].update(country_id=228,country_code='GB',country_name='United Kingdom'); c['routeros'].update(protected_interface='vlan-test',wg_interface='wg-test',routing_table='vpn-test'); (p/'config.json').write_text(json.dumps(c)); subprocess.run([sys.executable,str(ROOT/'tools/render_ha.py'),str(p/'config.json'),str(p/'out')],check=True)
   k=(p/'out/routeros/examples/kill-switch.rsc').read_text(); q=(p/'out/routeros/examples/policy-routing.rsc').read_text()
   self.assertIn('in-interface=vlan-test out-interface=!wg-test',k); self.assertIn('lookup-only-in-table table=vpn-test',q); self.assertNotIn('@@',k+q)

 def test_country_required(self):
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t); result=subprocess.run([sys.executable,str(ROOT/'tools/render_ha.py'),str(ROOT/'config.example.json'),str(p/'out')],capture_output=True,text=True); self.assertNotEqual(result.returncode,0); self.assertIn('Choose an AUTO country',result.stderr); self.assertFalse((p/'out').exists())
