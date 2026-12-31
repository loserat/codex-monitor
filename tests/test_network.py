import asyncio
from pathlib import Path
import tempfile
import unittest
from network_policy import Network, load, write
from scripts.relay import Relay


class Access(unittest.TestCase):
    def setUp(self):
        self.net = Network('192.168.3.8','192.168.3.0/24',8098,18098)
        self.rule = self.net.initial()

    def test_existing_agent_arguments(self):
        net=Network.from_agent('192.168.3.8','8098','192.168.3.0/24','18098')
        self.assertEqual(vars(net),vars(self.net))

    def test_allowed_peers(self):
        home = self.net.address
        other = '192.168.3.17'
        for mode,allowed in [('local',False),('list',False),('lan',True)]:
            p = dict(self.rule, mode=mode)
            self.assertTrue(self.net.permits(p, home,8098))
            self.assertEqual(self.net.permits(p, other,8098),allowed)
            self.assertFalse(self.net.permits(p,'192.168.4.17',8098))
        listed = self.net.validate(dict(self.rule, mode='list', allow=[other,other], port=9300))
        self.assertEqual(listed['allow'],[other])
        self.assertTrue(self.net.permits(listed,other,9300))
        self.assertFalse(self.net.permits(listed,'192.168.3.16',9300))
        self.assertFalse(self.net.permits(listed,other,8098))
        self.assertTrue(self.net.permits(listed,home,8098))
        self.assertTrue(self.net.permits(listed,home,9300))

    def test_no_expansion_or_reserved_ports(self):
        for addr in ('invalid','1.1.1.1','::1','192.168.3.1/24','192.168.3.255','192.168.3.0',self.net.address):
            with self.assertRaises(ValueError):
                self.net.validate(dict(self.rule,mode='list',allow=[addr]))
        for cfg in [dict(mode='list'),dict(mode='internet'),dict(allow=['192.168.3.1']*33)]:
            with self.assertRaises(ValueError):
                self.net.validate(dict(self.rule, **cfg))
        for port in [-1,0,22,443,18098,65536,'8234',True]:
            with self.assertRaises(ValueError):
                self.net.validate(dict(self.rule,port=port))
        for addr,net in [('1.1.1.1','0.0.0.0/0'),('192.168.1.1','192.168.2.0/24'),('127.0.0.1','127.0.0.0/8')]:
            with self.assertRaises(ValueError):
                Network(addr,net,8098,18098)

    def test_file_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'control'
            write(path,self.rule)
            self.assertEqual(self.net.validate(load(path)),self.rule)
            path.write_text('broken')
            self.assertEqual(load(path),{})

    def test_failed_bind_preserves_previous_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            relay=Relay(self.net,Path(tmp))
            async def fail(port):
                raise OSError('in use')
            relay.bind=fail
            async def attempt():
                await relay.apply(self.rule)
                with self.assertRaises(OSError):
                    await relay.apply(dict(self.rule,port=8199))
                self.assertEqual(relay.policy,self.rule)
                self.assertEqual(load(Path(tmp)/'active.json'),self.rule)
            asyncio.run(attempt())
