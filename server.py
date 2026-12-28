"""Original read-only MCP demo using synthetic data, no network or credentials."""
from mcp.server import MCPServer
from pydantic import BaseModel

mcp = MCPServer("Demo Shop")

class OrderResult(BaseModel):
    order_id: str
    found: bool
    status: str | None
    eta_days: int | None

class StockResult(BaseModel):
    sku: str
    found: bool
    available: int | None

@mcp.tool()
def lookup_order(order_id: str) -> OrderResult:
    """Read the status of an order from synthetic demo data."""
    if order_id == "1042":
        return OrderResult(order_id=order_id, found=True,
                           status="shipped", eta_days=2)
    return OrderResult(order_id=order_id, found=False,
                       status=None, eta_days=None)

@mcp.tool()
def lookup_stock(sku: str) -> StockResult:
    """Read available units of a SKU from synthetic demo data."""
    if sku == "MCP-KIT":
        return StockResult(sku=sku, found=True, available=7)
    return StockResult(sku=sku, found=False, available=None)

if __name__ == "__main__":
    mcp.run(transport="stdio")
