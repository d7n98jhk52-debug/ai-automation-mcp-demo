"""Independent end-to-end stdio tests; no import of server handlers."""
import unittest
from client import connection

class DemoContractTests(unittest.IsolatedAsyncioTestCase):
    async def test_exact_discovery_names_and_schemas(self):
        async with connection() as client:
            result = await client.list_tools()
            tools = {t.name: t for t in result.tools}
            self.assertEqual(set(tools), {"lookup_order", "lookup_stock"})
            for name, key, output_keys in [
                ("lookup_order", "order_id", {"order_id", "found", "status", "eta_days"}),
                ("lookup_stock", "sku", {"sku", "found", "available"}),
            ]:
                tool = tools[name]
                schema = tool.input_schema
                self.assertEqual(schema["type"], "object")
                self.assertEqual(set(schema["properties"]), {key})
                self.assertEqual(schema["properties"][key]["type"], "string")
                self.assertIn(key, schema["required"])
                self.assertEqual(set(tool.output_schema["properties"]), output_keys)

    async def test_known_order(self):
        async with connection() as client:
            r = await client.call_tool("lookup_order", {"order_id": "1042"})
            self.assertFalse(r.is_error)
            self.assertEqual(r.structured_content, {
                "order_id": "1042", "found": True, "status": "shipped", "eta_days": 2
            })

    async def test_missing_order(self):
        async with connection() as client:
            r = await client.call_tool("lookup_order", {"order_id": "9999"})
            self.assertFalse(r.is_error)
            self.assertEqual(r.structured_content, {
                "order_id": "9999", "found": False, "status": None, "eta_days": None
            })

    async def test_known_stock(self):
        async with connection() as client:
            r = await client.call_tool("lookup_stock", {"sku": "MCP-KIT"})
            self.assertFalse(r.is_error)
            self.assertEqual(r.structured_content, {
                "sku": "MCP-KIT", "found": True, "available": 7
            })

    async def test_missing_stock(self):
        async with connection() as client:
            r = await client.call_tool("lookup_stock", {"sku": "NO-SUCH-SKU"})
            self.assertFalse(r.is_error)
            self.assertEqual(r.structured_content, {
                "sku": "NO-SUCH-SKU", "found": False, "available": None
            })

    async def test_wrong_argument_type_rejected(self):
        async with connection() as client:
            r = await client.call_tool("lookup_order", {"order_id": 1042})
            self.assertTrue(r.is_error)
            self.assertIsNone(r.structured_content)

    async def test_missing_argument_rejected(self):
        async with connection() as client:
            r = await client.call_tool("lookup_stock", {})
            self.assertTrue(r.is_error)
            self.assertIsNone(r.structured_content)

if __name__ == "__main__":
    unittest.main(verbosity=2)
