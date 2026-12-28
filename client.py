"""A test MCP client, not an AI model or LLM-generated tool call."""
import asyncio
import json
import sys
from importlib.metadata import version
from pathlib import Path
from mcp import Client, StdioServerParameters

SERVER = Path(__file__).with_name("server.py").resolve()

def connection():
    return Client(StdioServerParameters(
        command=sys.executable, args=[str(SERVER)]
    ))

async def main():
    # The SDK starts a separate server process over stdio.
    async with connection() as client:
        listing = await client.list_tools()
        print(json.dumps({
            "demo": "test MCP client; synthetic data; no LLM inference",
            "mcp_sdk": version("mcp"),
            "transport": "stdio",
            "protocol_version": str(client.protocol_version),
            "tools": [tool.name for tool in listing.tools],
        }, indent=2))
        for name, args in [
            ("lookup_order", {"order_id": "1042"}),
            ("lookup_stock", {"sku": "MCP-KIT"}),
            ("lookup_order", {"order_id": "9999"}),
        ]:
            response = await client.call_tool(name, args)
            print(json.dumps({
                "tool": name,
                "arguments": args,
                "structured_content": response.structured_content,
                "is_error": response.is_error,
            }, indent=2))
            if response.is_error:
                raise RuntimeError(f"Unexpected tool error: {name}")

if __name__ == "__main__":
    asyncio.run(main())
