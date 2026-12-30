"""Local fault-injection MCP server. All orders and failures are synthetic."""
from collections import Counter
import asyncio
from typing import Literal, Any
from mcp.server import MCPServer
from pydantic import BaseModel

mcp = MCPServer("Read-only resilience lab")
calls = Counter()

class Envelope(BaseModel):
    # The envelope intentionally permits arbitrary business payloads so the
    # client can test an invalid payload even when the MCP envelope is valid.
    payload: dict[str, Any]

@mcp.tool()
async def lookup_order_lab(
    order_id: str,
    scenario: Literal["normal", "transient", "unavailable", "timeout", "malformed"],
) -> Envelope:
    """Read synthetic data; simulate controlled failures, never write."""
    calls[(order_id, scenario)] += 1
    if scenario == "unavailable" or (scenario == "transient" and calls[(order_id, scenario)] <= 2):
        return Envelope(payload={"kind": "temporarily_unavailable"})
    if scenario == "timeout":
        await asyncio.sleep(2.0)
    if scenario == "malformed":
        return Envelope(payload={"kind": "record", "order_id": order_id, "found": True,
                                 "status": "shipped", "eta_days": "two"})
    found = order_id == "1042"
    return Envelope(payload={"kind": "record", "order_id": order_id, "found": found,
                             "status": "shipped" if found else None,
                             "eta_days": 2 if found else None})

if __name__ == "__main__":
    mcp.run(transport="stdio")
