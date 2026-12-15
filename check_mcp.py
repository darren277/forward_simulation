"""Exercise discovery and invocation over an actual stdio MCP session."""
import asyncio
import json
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check():
    server = StdioServerParameters(command="python", args=["mcp_server.py"])
    async with stdio_client(server) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            await client.initialize()
            tools = await client.list_tools()
            assert tools.tools[0].name == "simulate_interventions"
            scenario = json.loads(Path("example.json").read_text())
            result = await client.call_tool("simulate_interventions", {"scenario": scenario})
            assert not result.isError, result
            print(result.content[0].text)


if __name__ == "__main__":
    asyncio.run(check())
