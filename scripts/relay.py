"""Apply the access policy on macOS, before Docker obscures the TCP peer."""
import asyncio
import sys
import time
from pathlib import Path
from network_policy import Network, load, write


async def pipe(reader, writer):
    while chunk := await asyncio.wait_for(reader.read(65536), 90):
        writer.write(chunk)
        await writer.drain()


class Relay:
    def __init__(self, net, directory):
        self.net = net
        self.directory = directory
        self.policy = net.initial('local')
        self.clients = {}
        self.extra = None
        self.error = None
        self.last = None

    async def connection(self, reader, writer):
        other = None
        tasks = []
        try:
            peer = writer.get_extra_info("peername")[0]
            port = writer.get_extra_info("sockname")[1]
            if not self.net.permits(self.policy, peer, port):
                return
            self.clients[writer] = (peer, port)
            upstream, other = await asyncio.open_connection("127.0.0.1", self.net.internal)
            tasks = [asyncio.create_task(pipe(reader, other)), asyncio.create_task(pipe(upstream, writer))]
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        except OSError:
            pass
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            self.clients.pop(writer, None)
            writer.close()
            if other:
                other.close()

    def disconnect(self):
        for writer, (peer, port) in list(self.clients.items()):
            if not self.net.permits(self.policy, peer, port):
                writer.close()

    async def bind(self, port):
        return await asyncio.start_server(self.connection, self.net.address, port, reuse_port=False)

    async def apply(self, candidate, save=True):
        policy = self.net.validate(candidate)
        new = self.extra
        if policy['port'] != self.policy['port']:
            new = None if policy['port'] == self.net.base else await self.bind(policy['port'])
        try:
            if save:
                write(self.directory/'active.json', policy)
        except OSError:
            if new and new != self.extra:
                new.close()
            raise
        if self.extra and new != self.extra:
            self.extra.close()
        self.extra = new
        self.policy = policy
        # Reject new peers immediately. Leave the final HTTPS response time to drain.
        asyncio.get_running_loop().call_later(1.0, self.disconnect)

    def reply(self):
        write(self.directory/'status.json', dict(active=self.policy, address=self.net.address,
              subnet=str(self.net.lan), base=self.net.base, internal=self.net.internal,
              error=self.error, reply=self.last, ts=time.time()))

    async def run(self):
        async with await self.bind(self.net.base):
            try:
                await self.apply(load(self.directory/'active.json'), save=False)
            except (OSError, ValueError):
                self.error = 'fallback'
            heartbeat = 0
            try:
                while True:
                    request = load(self.directory/'request.json')
                    token = request.get('revision')
                    if (isinstance(token, str) and len(token)==24 and token != self.last
                            and request.get('base') == self.policy['revision']
                            and isinstance(request.get('expires'), (int, float))
                            and time.time() < request['expires'] <= time.time()+10):
                        self.last = token
                        try:
                            await self.apply(request)
                            self.error = None
                        except (OSError, ValueError):
                            self.error = 'rejected'
                        heartbeat = 0
                    if time.monotonic() >= heartbeat:
                        try:
                            self.reply()
                        except OSError:
                            pass
                        heartbeat = time.monotonic()+5
                    await asyncio.sleep(.25)
            finally:
                if self.extra:
                    self.extra.close()
                for writer in self.clients:
                    writer.close()


if __name__ == '__main__':
    asyncio.run(Relay(Network.from_agent(*sys.argv[1:]), Path(__file__).parent/'network').run())
