# Build a tiny local MCP server - verified tutorial project

**Status:** REAL execution on Windows, 28 December 2026. All seven end-to-end subprocess tests passed (7.613 seconds). This is an original **test MCP client**, not an AI model and not an LLM-generated tool call. All records are invented demo fixtures. No API credentials, internet service, database, write operation, or LLM call is used during execution; package installation is the only network dependency.

## Reproduce

Python 3.11+ is required by the SDK. Verified with Python 3.12.10 on Windows and official **mcp==2.4.1**, PyPI release December 23, 2026 (MIT). Version 2 uses `MCPServer` and `Client`, NOT the removed v1 `mcp.server.fastmcp` import.

PowerShell, from the cloned repository or extracted project directory:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe client.py
.\.venv\Scripts\python.exe -m unittest -v test_demo
```

For the exact tested Windows dependency environment, install `requirements-lock-win.txt` instead of `requirements.txt`. On other platforms use their native virtual environment commands, then install `mcp==2.4.1`.

Run `capture_evidence.py` with that Python interpreter to independently execute the client and tests, save true stdout/stderr and parse the actual JSON records into `demo_evidence.json`. It exits nonzero if either client or tests fail.

## What happens

The server registers two type-hinted read-only tools. The independent Python client starts `server.py` in a separate process via the SDK's stdio transport. The SDK negotiates the protocol, exposes schemas and calls tools using explicit JSON arguments. The actual run negotiated protocol **2026-07-28**. No port or remote host is used. Returned Pydantic response models are serialized into structured results.

| Called tool | Input | Actual structured result |
|---|---|---|
| lookup_order | {"order_id":"1042"} | {"order_id":"1042","found":true,"status":"shipped","eta_days":2} |
| lookup_stock | {"sku":"MCP-KIT"} | {"sku":"MCP-KIT","found":true,"available":7} |
| lookup_order | {"order_id":"9999"} | {"order_id":"9999","found":false,"status":null,"eta_days":null} |

Missing records are ordinary tool results, so `is_error=false`: the lookup succeeded and explicitly found nothing. Missing arguments or wrong input types are rejected by the SDK, so `is_error=true`. No fake shipment date or stock number is returned for unknown records.

These read-only functions are demonstrations of least privilege at the application level, not proof that the MCP protocol on its own enforces read-only permissions. A real integration must authenticate users, authorize operations/records, validate tool inputs and outputs, handle untrusted content, and ask for approval before consequential actions. MCP itself does not guarantee truthful or reliable model answers, and this demonstration does not claim that a real model produced the results.

## Verification

The seven tests open real independent stdio subprocess connections and do not import the server functions directly. They verify exact discovered tool names, required string inputs and structured output field definitions, correct known order and stock, explicit missing order and stock, and rejection of missing/incorrect argument types. Actual `test_results.txt`: **Ran 7 tests in 7.613s - OK**. Both processes exited 0 according to `execution_status.json`. The initial test harness mismanaged AnyIO's async cleanup scope; corrected tests open/close in the same coroutine. This was a harness issue, not a change to the server's business results.

## Primary sources and SDK license

- [Official MCP Python SDK 2.4.1, PyPI](https://pypi.org/project/mcp/2.4.1/) (MIT; inspected 28 December 2026).
- [Official Python SDK repository](https://github.com/modelcontextprotocol/python-sdk).
- [Client transports (stdio, HTTP and SSE)](https://py.sdk.modelcontextprotocol.io/client/transports/).
- [Structured output and schemas](https://py.sdk.modelcontextprotocol.io/servers/structured-output/).
- [v1 to v2 migration](https://py.sdk.modelcontextprotocol.io/migration/).
- [Model Context Protocol](https://modelcontextprotocol.io/).

Code and synthetic fixtures authored for AI Automation Studio. No external proprietary source material or real customer information included. Dependency versions shown in the Windows lock file; package distribution is not included in the ZIP.

**Demo label:** Actual local MCP test client | synthetic demo data | no model inference.
