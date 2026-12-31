"""Install or update only the Codex Monitor user relay. No system service changes."""
import argparse
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys
import time

os.umask(0o077)
root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from network_policy import Network, load, write

parser = argparse.ArgumentParser()
parser.add_argument('--update', action='store_true', help='Vorhandene Weiterleitung aktualisieren')
parser.add_argument('--config', type=Path, default=root)
args = parser.parse_args()
dotenv = args.config / '.env'
env = dict(line.split("=", 1) for line in dotenv.read_text().splitlines() if "=" in line)
if env.get('PUBLISH_IP') != '127.0.0.1':
    sys.exit('Docker muss nur über 127.0.0.1 erreichbar sein.')
state = Path.home() / ".codex-monitor"
directory = state/'network'
script = state / "relay.py"
policy = state / "network_policy.py"
name = 'local.codex-monitor.relay'
file = Path.home() / 'Library/LaunchAgents' / (name + '.plist')
domain = 'gui/'+str(os.getuid())
values = [env[k] for k in ('BIND_IP','PORT','LAN','PUBLISH_PORT')]
net = Network.from_agent(*values)
if not re.fullmatch(r'/[a-zA-Z0-9_./-]+', str(directory)) or env.get('RELAY_DIR',str(directory)) != str(directory):
    sys.exit('Bitte den Pfad für die Netzwerksteuerung prüfen.')
if args.update:
    installed = plistlib.loads(file.read_bytes())
    if installed['Label'] != name or installed['ProgramArguments'][1:] != [str(script), *values]:
        sys.exit('Die vorhandene Weiterleitung hat eine andere Konfiguration.')
elif file.exists():
    sys.exit('Zum Aktualisieren --update verwenden.')

state.mkdir(exist_ok=True)
directory.mkdir(exist_ok=True)
if not (directory/'active.json').exists():
    if args.update and 'RELAY_DIR' in env:
        sys.exit('Regeldatei fehlt. Die Freigabe wurde nicht verändert.')
    write(directory/'active.json',net.initial())
else:
    net.validate(load(directory/'active.json'))


def replace(path, data):
    tmp = path.with_suffix('.next')
    with tmp.open('xb') as f:
        f.write(data)
    os.replace(tmp,path)


previous = {p:p.read_bytes() if p.exists() else None for p in (script,policy)}
since = time.time()
if args.update:
    subprocess.run(['launchctl','bootout',domain+'/'+name],check=True)
else:
    file.parent.mkdir(exist_ok=True, parents=True)
    with file.open('xb') as f:
        plistlib.dump(dict(Label=name, KeepAlive=True, StandardErrorPath=str(state / 'relay.log'),
                           ProgramArguments=[sys.executable,str(script),*values]), f)
try:
    replace(policy,(root/'network_policy.py').read_bytes())
    replace(script,(root/'scripts/relay.py').read_bytes())
    subprocess.run(['launchctl','bootstrap',domain,str(file)],check=True)
    for _ in range(90):
        status = load(directory/'status.json')
        if status.get('ts',0)>since and status.get('address')==net.address:
            break
        time.sleep(.25)
    else:
        raise RuntimeError('Kein aktueller Status der Weiterleitung.')
    if 'RELAY_DIR' not in env:
        with dotenv.open('a') as f:
            f.write('\nRELAY_DIR='+str(directory)+'\n')
except Exception:
    if args.update:
        subprocess.run(['launchctl','bootout',domain+'/'+name],stderr=subprocess.DEVNULL)
        for path,prior in previous.items():
            if prior is not None:
                replace(path,prior)
        subprocess.run(['launchctl','bootstrap',domain,str(file)],check=True)
    raise
print('Weiterleitung aktiv', status['address'], status['active']['port'], status['active']['mode'])
