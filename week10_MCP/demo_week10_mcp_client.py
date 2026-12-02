# W10 最小 MCP 客户端：发现工具 -> 调用工具
# 运行：python week10_MCP/demo_week10_mcp_client.py
import asyncio
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = Path(__file__).with_name('hsk_mcp_server.py')


async def main():
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER)],
        env=os.environ.copy(),
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            names = [t.name for t in tools.tools]
            print('TOOLS:', names)

            calls = [
                ('hsk_level', {'word': '把'}),
                ('list_by_level', {'level': '3'}),
                ('count_by_level', {'level': '3'}),
            ]
            for name, args in calls:
                result = await session.call_tool(name, args)
                text = result.content[0].text if result.content else ''
                print('%s(%r) -> %s' % (name, args, text))


if __name__ == '__main__':
    asyncio.run(main())
