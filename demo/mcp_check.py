"""Talk to `afara serve` the way an agent does (MCP over stdio) and time each call.

Usage: uv run --project .. python mcp_check.py
"""
import asyncio
import time

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

CALLS = [
    ("Andika kazi ya Python inayohesabu wastani wa orodha ya namba.", "swh_Latn", "eng_Latn"),
    ("Kwa nini msimbo wangu unashindwa wakati orodha ni tupu?", "swh_Latn", "eng_Latn"),
    ("Use `statistics.mean(xs)` and check that the list is not empty first.", "eng_Latn", "swh_Latn"),
]


async def main():
    async with stdio_client(StdioServerParameters(command="afara", args=["serve"])) as (read, write):
        async with ClientSession(read, write) as s:
            await s.initialize()
            print("tools:", [t.name for t in (await s.list_tools()).tools])
            for text, src, tgt in CALLS:
                t = time.perf_counter()
                r = await s.call_tool("translate", {"text": text, "source": src, "target": tgt})
                print(f"{time.perf_counter() - t:5.2f}s  {src} -> {tgt}: {r.content[0].text}")


asyncio.run(main())
