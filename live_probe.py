"""Optional per-command test MCP client used for the tutorial's terminal recording."""
import asyncio,json,sys
from client import connection
from importlib.metadata import version
async def main():
    key=sys.argv[1]
    async with connection() as c:
        if key=='discovery':
            result=await c.list_tools()
            print(json.dumps({'mcp_sdk':version('mcp'),'transport':'stdio','protocol_version':str(c.protocol_version),'tools':[t.name for t in result.tools]},indent=2))
        else:
            tool,args={
                'order':('lookup_order',{'order_id':'1042'}),
                'stock':('lookup_stock',{'sku':'MCP-KIT'}),
                'missing':('lookup_order',{'order_id':'9999'}),
                'invalid':('lookup_order',{'order_id':1042}),
                'missing_arg':('lookup_stock',{})
            }[key]
            result=await c.call_tool(tool,args)
            print(json.dumps({'tool':tool,'arguments':args,'structured_content':result.structured_content,'is_error':result.is_error},indent=2))
asyncio.run(main())
