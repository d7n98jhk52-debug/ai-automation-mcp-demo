# When AI Tools Fail — Building Reliable AI Workflows with MCP

A reproducible, local **fault-injection lab**, continuing AI Automation Studio's *Beyond the Prompt*. This is a deterministic Python test client using the official MCP SDK; it is **not an AI agent, not an LLM-generated tool call, and not a production service**. All order records and injected faults are synthetic. No API credentials, customer data, external network requests or business mutations are involved in the runtime experiment.

## Reproduce

From the repository root, using Python 3.12 and the existing OS-specific dependency lock.

### Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip --isolated install --index-url https://pypi.org/simple -r requirements-lock-linux.txt
.venv/bin/python -m pip check
cd examples/resilient-workflows
../../.venv/bin/python resilient_client.py all
../../.venv/bin/python resilient_client.py compare
../../.venv/bin/python -m unittest -v test_resilience
```

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock-win.txt
.\.venv\Scripts\python.exe -m pip check
cd examples/resilient-workflows
..\..\.venv\Scripts\python.exe resilient_client.py all
..\..\.venv\Scripts\python.exe resilient_client.py compare
..\..\.venv\Scripts\python.exe -m unittest -v test_resilience
```

Use a fresh clone of the branch or a checked-out commit containing this directory. The Linux environment is verified with Python 3.12.16 and MCP 2.4.1 (protocol 2026-07-28). The Windows commands use the original project's separate Windows lock; this new example has not been independently run on Windows. Internet access is needed for dependency installation but not the local experiment.

## Architecture

```text
Deterministic client -> allowlisted read-only tool -> local MCP stdio process
                     <- envelope with synthetic record or controlled fault
                     -> strict business-payload validation
                     -> success / valid missing / safe stop
                     -> retry eligible temporary fault (bounded, exponential)
```

The previous episode's server/client/tests are untouched. This separate server exposes only `lookup_order_lab`. It recreates the known synthetic order 1042 (shipped, ETA 2 days) and the missing order 9999. Each case opens a fresh stdio session, including each arm of the one-vs-three-attempt comparison, so the injected transient counter resets. The wrapper's `payload` permits arbitrary JSON data deliberately; the client validates field names, exact types, record identity and missing-record consistency. The malformed example has a valid outer envelope carrying an invalid business payload, not malformed JSON bytes.

## Lab cases

| Command argument | Injected behavior | Expected outcome |
|---|---|---|
| success | known 1042 | success, one attempt, exact validated record |
| missing | unknown 9999 | missing, one attempt, no fabricated record |
| invalid | numeric 1042 in string field | SDK rejects argument; terminal tool error |
| transient | first two calls unavailable | retry with 100 ms then 200 ms delay; third succeeds |
| unavailable | always unavailable | stop after three attempts |
| timeout | server actually waits two seconds | 600 ms SDK-call deadline, three attempts then safe stop |
| malformed | ETA string "two" instead of integer | validation stops after one attempt |
| compare | same transient fault, fresh sessions | one attempt stops; three-attempt policy succeeds |

Run any case individually by replacing `all` in the command. The timeout limits the tool call, not the entire process startup/cleanup. It is not a promise of overall response latency. Timing may vary by host. Only an explicit temporary-unavailable envelope and a real call timeout are treated as retryable; unknown SDK/protocol failures and generic tool errors fail closed. No failure response becomes a fabricated business record. A fixed allowlist prevents invoking a mutating or unknown tool at all, regardless of its annotations. In real systems, side-effecting calls may have been committed despite a timeout: automatic retry without idempotency, durable deduplication and separate authorization can duplicate actions. This lab makes no such calls.

The JSON-lines log contains only case, attempt, outcome, delay and synthetic validated values. It does not expose credentials or external data. Actual timing in the timeout fixture is induced by `asyncio.sleep(2.0)` in the server and cancellation of the SDK call after 0.6 seconds in the client. The backoff is an actual async sleep, not a fake printed delay. No jitter is included because the lab is deterministic; production systems generally need jitter and a total deadline. A separate SDK connection startup failure is outside this call-level retry policy and terminates execution instead of inventing a result.

## Verification and limits

The nine tests execute the real local MCP process (except the allowlist unit test, which deliberately supplies no client). The tests cover the seven cases, a no-call policy gate and a real comparison with a one-attempt retry budget. See the genuine clean-environment execution logs in `evidence/`. The prior seven baseline tests also run separately unchanged.

This is educational code, not a production resilience framework. It does not demonstrate a remote service outage, production SLAs, actual LLM inference, concurrent requests, authentication, process reconnection, a circuit breaker or side-effect deduplication. Use real authorization and least privilege, service-specific error classification, an end-to-end deadline, cancellation-aware transports, bounded backoff with jitter and observability when designing a production integration.

Sources: [Official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk), [SDK 2.4.1 on PyPI](https://pypi.org/project/mcp/2.4.1/), [MCP specification](https://modelcontextprotocol.io/), [Python asyncio timeouts](https://docs.python.org/3/library/asyncio-task.html#timeouts). The source is original for the tutorial, and dependency versions are pinned by the repository's existing lockfiles.
