"""Private IPv4 access policy shared by the monitor and its macOS TCP relay."""
import ipaddress
import json
import os
from pathlib import Path
import secrets
import tempfile


def load(path):
    try:
        if path.stat().st_size <= 8192:
            obj = json.loads(path.read_text())
            if isinstance(obj, dict):
                return obj
    except (OSError, ValueError):
        pass
    return {}


def write(path: Path, obj: dict):
    # No partial reads between the host and the container.
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            json.dump(obj, f, separators=(',', ':'))
            f.flush()
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


class Network:
    @classmethod
    def from_agent(cls, address, port, subnet, target):
        # Keep the existing LaunchAgent argument order across updates.
        return cls(address, subnet, port, target)

    def __init__(self, address, subnet, base, internal):
        self.address = str(ipaddress.IPv4Address(address))
        self.lan = ipaddress.IPv4Network(subnet)
        private = ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')
        if not any(self.lan.subnet_of(ipaddress.IPv4Network(n)) for n in private):
            raise ValueError('Nur private IPv4-Netze sind zulässig.')
        self.client(address)
        self.base = int(base)
        self.internal = int(internal)

    def client(self, value):
        try:
            ip = ipaddress.IPv4Address(value)
        except (ValueError, TypeError):
            raise ValueError('Bitte vollständige IPv4-Adressen eingeben.') from None
        if ip not in self.lan or (self.lan.prefixlen < 31 and ip in (self.lan.network_address, self.lan.broadcast_address)):
            raise ValueError(f'Nur Geräteadressen aus {self.lan} sind zulässig.')
        return str(ip)

    def initial(self, mode='lan'):
        return self.validate(dict(mode=mode, port=self.base, allow=[], revision=secrets.token_hex(12)))

    def validate(self, policy):
        mode, port, allow, revision = (policy.get(k) for k in ('mode', 'port', 'allow', 'revision'))
        if mode not in ('lan', 'list', 'local') or not isinstance(revision, str) or len(revision) != 24:
            raise ValueError('Ungültige Netzwerkregel.')
        if type(port) is not int or not (1024 <= port <= 65535) or port == self.internal:
            raise ValueError('Freien Port von 1024 bis 65535 wählen. Der interne Port ist reserviert.')
        if not isinstance(allow, list) or len(allow) > 32 or any(not isinstance(a,str) for a in allow):
            raise ValueError('Höchstens 32 Geräteadressen angeben.')
        clients = list(dict.fromkeys(self.client(a) for a in allow))
        if self.address in clients:
            raise ValueError('Der Server ist automatisch zugelassen.')
        if mode == 'list' and not clients:
            raise ValueError('Mindestens eine Geräteadresse angeben.')
        return dict(mode=mode, port=port, allow=clients, revision=revision)

    def permits(self, policy, peer, port):
        if peer == self.address:
            return port in (self.base, policy['port'])
        if port != policy['port'] or ipaddress.ip_address(peer) not in self.lan:
            return False
        return policy['mode']=='lan' or (policy['mode']=='list' and peer in policy['allow'])
