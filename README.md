# Build a tiny local MCP server - verified tutorial project

Companion project for **AI Automation Studio — BEYOND THE PROMPT, Field Notes (Episode 01)**.

- [YouTube channel — AI Automation Studio](https://www.youtube.com/@AIAutomationLabTV)
- [Watch the tutorial — Build Your First MCP Server in Python](https://youtu.be/jCUIEdXyBNo)
- **License:** [MIT](LICENSE)

**Status:** REAL executions on Windows and Linux, 28 December 2026. All seven end-to-end subprocess tests passed on Windows (7.613 seconds) and again from a fresh public Git clone on Linux (29.609 seconds). This is an original **test MCP client**, not an AI model and not an LLM-generated tool call. All records are invented demo fixtures. The demo tools never modify business records, contact an external service or call an LLM. They require no credentials or database. Cloning and dependency installation require network access; the local MCP run does not. The optional evidence-capture script writes only its local result files.

## Reproduce

Python 3.11+ is required by the SDK. Verified with Python 3.12.10 on Windows, Python 3.12.16 on Linux, and official **mcp==2.4.1**, PyPI release December 23, 2026 (MIT). Version 2 uses `MCPServer` and `Client`, NOT the removed v1 `mcp.server.fastmcp` import.

### Windows PowerShell (verified Python 3.12.10)

Install Git and Python 3.12 if they are not already available. From a directory where you want to place a fresh copy, run each command in order:

```powershell
git clone https://github.com/d7n98jhk52-debug/ai-automation-mcp-demo.git
cd ai-automation-mcp-demo
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "from importlib.metadata import version; print(version('mcp'))"
.\.venv\Scripts\python.exe client.py
.\.venv\Scripts\python.exe -m unittest -v test_demo
```

The version check should print `2.4.1`. The client discovers `lookup_order` and `lookup_stock`, calls the tools with explicit JSON arguments and prints structured results. The test runner should report seven passing tests (`OK`). To recreate the exact tested Windows dependency environment rather than just pinning MCP itself, replace the install command with:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-lock-win.txt
.\.venv\Scripts\python.exe -m pip check
```

No virtual environment activation or global package installation is necessary. For an extracted ZIP, skip the first two commands and run the rest from its project folder.

### Linux (verified from a fresh public clone, Python 3.12.16)

```bash
git clone --depth 1 https://github.com/d7n98jhk52-debug/ai-automation-mcp-demo.git project
cd project
python3 -m venv .venv
.venv/bin/python -m pip --isolated install --index-url https://pypi.org/simple --no-input --disable-pip-version-check --progress-bar off -r requirements-lock-linux.txt
.venv/bin/python -m pip check
.venv/bin/python -c "from importlib.metadata import version; print(version('mcp'))"
.venv/bin/python client.py
.venv/bin/python -m unittest -v test_demo
```

The recorded Linux run tested source commit `41771216157f878803e6b0c8bc15405acb7ececc`, deriving its dependency lock with `grep -v '^pywin32==' requirements-lock-win.txt > ../requirements-lock-linux.txt` and installing from the official PyPI index. The checked-in `requirements-lock-linux.txt` reproduces the same pinned package list without that Windows-only dependency. The version check reported SDK 2.4.1; `pip check` reported `No broken requirements found.` The client produced the same structured results as on Windows and all seven tests passed. Python 3.11 or newer is supported by the SDK, but 3.12.16 is the version actually used in this Linux run.

For macOS, use the same local virtual environment commands, but replace the install command with `.venv/bin/python -m pip install -r requirements.txt`. macOS was not independently tested.

### Capture fresh run evidence (optional)

```powershell
.\.venv\Scripts\python.exe capture_evidence.py
```

On macOS/Linux, run `.venv/bin/python capture_evidence.py`. This independently executes the client and tests, saves local stdout/stderr, and parses the actual JSON records into `demo_evidence.json`. It exits nonzero if either client or tests fail.

### Run the individual tutorial probes (optional)

The recorded terminal replay used a small auxiliary test client, `live_probe.py`, to show discovery and each call separately. It uses the same canonical `client.connection()` and `server.py` as the ordinary client and tests. The helper is included here at the repository root; the recorded layout had it next to the cloned `project` folder, which is why the film commands show `../live_probe.py`. Only the relative import location was adapted for this repository.

From this repository root, after installing the dependencies, run:

```bash
.venv/bin/python live_probe.py discovery
.venv/bin/python live_probe.py order
.venv/bin/python live_probe.py stock
.venv/bin/python live_probe.py missing
.venv/bin/python live_probe.py invalid
.venv/bin/python live_probe.py missing_arg
.venv/bin/python -m unittest -v test_demo
```

On Windows PowerShell, replace the interpreter `.venv/bin/python` with `.\.venv\Scripts\python.exe`. The first probe discovers the two tools. The next three call the real server with the synthetic values from the table below. The `invalid` probe sends an integer where a string is required; `missing_arg` omits a required argument. These display the SDK's real `is_error=true` validation response, unlike a valid but missing record (`found=false`, `is_error=false`). The probes deliberately print the response, including an expected validation error, rather than treating that displayed error as a process failure. Use the independent test suite to assert behavior and process success.

The optional recording-privacy helper `safe_pty/sitecustomize.py` sets Python's `asyncio` logger level to ERROR, removing lower-severity asyncio logging, including slow-task diagnostics that can expose runtime paths. It does not modify tests, assertions, business results, server functions, or normal unittest output. The preferred normal test command above does not use this helper. The filmed test command used `PYTHONPATH=../safe_pty` because that helper was beside the clone; to reproduce the recording-only logging setting from the repository root on Linux:

```bash
PYTHONPATH=safe_pty .venv/bin/python -m unittest -v test_demo
```

Do not use the optional helper when debugging asyncio warnings. The film is an edited replay of genuine timed terminal execution, not a live model's response. Neither helper uses a real customer record, a credential, or an external API.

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

The seven tests open real independent stdio subprocess connections and do not import the server functions directly. They verify exact discovered tool names, required string inputs and structured output field definitions, correct known order and stock, explicit missing order and stock, and rejection of missing/incorrect argument types. Actual `test_results.txt`: **Ran 7 tests in 7.613s - OK**. Both original Windows processes exited 0 according to `execution_status.json`. The subsequent Linux verification used a fresh public clone and clean `.venv`, pinned Linux dependencies, and the same unchanged client/server/test files; seven tests passed in 29.609 seconds. The repository's checked-in `test_results.txt` and `demo_evidence.json` remain the genuine original Windows captures, not a Linux transcript. The initial test harness mismanaged AnyIO's async cleanup scope; corrected tests open/close in the same coroutine. This was a harness issue, not a change to the server's business results.

## Primary sources and SDK license

- [Official MCP Python SDK 2.4.1, PyPI](https://pypi.org/project/mcp/2.4.1/) (MIT; inspected 28 December 2026).
- [Official Python SDK repository](https://github.com/modelcontextprotocol/python-sdk).
- [Client transports (stdio, HTTP and SSE)](https://py.sdk.modelcontextprotocol.io/client/transports/).
- [Structured output and schemas](https://py.sdk.modelcontextprotocol.io/servers/structured-output/).
- [v1 to v2 migration](https://py.sdk.modelcontextprotocol.io/migration/).
- [Model Context Protocol](https://modelcontextprotocol.io/).

Code and synthetic fixtures authored for AI Automation Studio. No external proprietary source material or real customer information included. Dependency versions are recorded in the separate Windows and Linux lock files; dependency packages themselves are not checked into this repository.

## License

This tutorial's source code and associated documentation are available under the [MIT License](LICENSE). Third-party dependencies retain their respective licenses.

**Demo label:** Actual local MCP test client | synthetic demo data | no model inference.
