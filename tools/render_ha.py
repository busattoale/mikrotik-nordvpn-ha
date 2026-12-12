#!/usr/bin/env python3
"""Generate local RouterOS and HA files; never connect to a router."""
import argparse, json, pathlib, re, shutil, ipaddress
from urllib.parse import urlsplit

def render(config, out):
    root=pathlib.Path(__file__).resolve().parents[1]
    cfg=json.loads(pathlib.Path(config).read_text()); r=cfg['routeros']; out=pathlib.Path(out)
    def token(v, pattern):
        if not re.fullmatch(pattern,str(v)): raise ValueError(f'Invalid parameter: {v!r}')
        return str(v)
    def number(v,lo,hi):
        if type(v) is not int or not lo<=v<=hi: raise ValueError('Numeric parameter out of range')
        return v
    if any(r.get(k) is None for k in ('country_id','country_code','country_name')):
        raise ValueError('Choose an AUTO country: set country_id, country_code and country_name from the provider catalog')
    values={'COUNTRY_ID':number(r['country_id'],1,300),'COUNTRY_CODE':token(r['country_code'],r'[A-Z]{2}'),'COUNTRY_NAME':token(r['country_name'],r'[A-Za-z][A-Za-z .-]{0,60}'),'WG_INTERFACE':token(r['wg_interface'],r'[A-Za-z0-9_-]+'),'ROUTING_TABLE':token(r['routing_table'],r'[A-Za-z0-9_-]+'),'TUNNEL_IP':str(ipaddress.IPv4Address(r['tunnel_ip'])),'MIN_CHANGE_NS':number(r['min_change_hours'],1,168)*3600000000000,'RECOVERY_NS':number(r['recovery_minutes'],1,1440)*60000000000,'LOAD_GAIN':number(r['load_gain'],1,100),'HEALTH_INTERVAL':token(r['health_interval'],r'[1-9][0-9]*[smh]'),'AUTO_INTERVAL':token(r['auto_interval'],r'[1-9][0-9]*[smh]')}
    values['PROTECTED_INTERFACE']=token(r.get('protected_interface','vlan-vpn-example'),r'[A-Za-z0-9_-]+')
    if values['PROTECTED_INTERFACE']==values['WG_INTERFACE']: raise ValueError('Protected interface must differ from WireGuard')
    refresh=number(cfg.get('active_server_refresh_seconds',1800),900,86400)
    mapping=cfg['entity_map']; expected=json.loads((root/'config.example.json').read_text())['entity_map']
    if set(mapping)!=set(expected): raise ValueError('Entity mapping keys must match example')
    for old,new in mapping.items(): token(new,re.escape(old.split('.')[0])+r'\.[a-z0-9_]+')
    url=cfg['router_url'].rstrip('/'); u=urlsplit(url)
    if u.scheme!='https' or not u.hostname or u.username or u.password or u.path or u.query or u.fragment or not re.fullmatch(r'https://[A-Za-z0-9.:-]+',url): raise ValueError('Use an HTTPS router origin without credentials')
    if out.exists(): raise ValueError('Output directory must not exist')
    shutil.copytree(root/'homeassistant',out/'homeassistant'); (out/'routeros').mkdir()
    for f in (root/'routeros').glob('*.template'):
        s=re.sub(r'@@([A-Z_]+)@@',lambda m:str(values[m[1]]),f.read_text()); (out/'routeros'/f.name.removesuffix('.template')).write_text(s)
    (out/'routeros/examples').mkdir()
    for f in (root/'routeros/examples').glob('*.template'):
        s=re.sub(r'@@([A-Z_]+)@@',lambda m:str(values[m[1]]),f.read_text())
        (out/'routeros/examples'/f.name.removesuffix('.template')).write_text(s)
    for f in (out/'homeassistant').rglob('*.yaml'):
        s=f.read_text()
        for old,new in mapping.items(): s=re.sub(re.escape(old)+r'(?![a-z0-9_])',lambda m:new,s)
        s=s.replace('wg-vpn',str(values['WG_INTERFACE'])).replace('int(106)',f'int({values["COUNTRY_ID"]})')
        if f.name=='nordvpn.yaml': s=s.replace('scan_interval: 1800',f'scan_interval: {refresh}')
        if f.name=='secrets.example.yaml': s=s.replace('https://router.example.invalid:8443',url).replace('router.example.invalid',u.hostname)
        f.write_text(s)
    print('Generated local files. Schedulers are disabled; review and test before enabling.')
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('config'); p.add_argument('output'); a=p.parse_args(); render(a.config,a.output)
