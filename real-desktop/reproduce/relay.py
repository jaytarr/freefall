import asyncio
import json
import sys
from pathlib import Path
from websockets.asyncio.client import connect
from websockets.asyncio.server import serve

port_file, upstream, log = sys.argv[1:]

async def relay(client):
    async with connect(upstream, max_size=None) as brain:
        async def forward(source, target, direction):
            async for message in source:
                if isinstance(message, str):
                    item = json.loads(message)
                    if item.get("type") not in {"media.frame.meta", "ping", "pong"}:
                        with Path(log).open("a") as f:
                            f.write(json.dumps({"direction": direction, "event": item}, ensure_ascii=False) + "\n")
                await target.send(message)
        tasks = [asyncio.create_task(forward(client, brain, "client")), asyncio.create_task(forward(brain, client, "brain"))]
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in pending:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

async def main():
    async with serve(relay, "127.0.0.1", 0, max_size=None) as server:
        Path(port_file).write_text(str(server.sockets[0].getsockname()[1]))
        await asyncio.Future()

asyncio.run(main())
