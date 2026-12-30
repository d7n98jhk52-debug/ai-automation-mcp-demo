"""Deterministic MCP test client, not an LLM or autonomous agent."""
import asyncio
import json
import sys
import argparse
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from mcp import Client, StdioServerParameters

SERVER = Path(__file__).with_name("fault_server.py").resolve()
READ_ONLY_TOOLS = frozenset({"lookup_order_lab"})
MAX_ATTEMPTS = 3
TIMEOUT_SECONDS = 0.6
BASE_DELAY_SECONDS = 0.1
CASES = {
    "success": ("1042", "normal"),
    "missing": ("9999", "normal"),
    "invalid": (1042, "normal"),
    "transient": ("1042", "transient"),
    "unavailable": ("1042", "unavailable"),
    "timeout": ("1042", "timeout"),
    "malformed": ("1042", "malformed"),
}

@dataclass(frozen=True)
class Outcome:
    status: str
    attempts: int
    reason: str
    record: dict | None = None

def connection():
    return Client(StdioServerParameters(command=sys.executable, args=[str(SERVER)]))

def decode(response, order_id):
    # Treat unspecified MCP errors as terminal, never retry from free-form text.
    if response.is_error:
        return "stop", "tool_error", None
    content = response.structured_content
    if not isinstance(content, dict) or set(content) != {"payload"}:
        return "stop", "malformed_response", None
    payload = content["payload"]
    if payload == {"kind": "temporarily_unavailable"}:
        return "retry", "temporarily_unavailable", None
    expected = {"kind", "order_id", "found", "status", "eta_days"}
    if (not isinstance(payload, dict) or set(payload) != expected
        or payload["kind"] != "record" or payload["order_id"] != order_id
        or type(payload["order_id"]) is not str or type(payload["found"]) is not bool):
        return "stop", "malformed_response", None
    if not payload["found"]:
        if payload["status"] is not None or payload["eta_days"] is not None:
            return "stop", "malformed_response", None
        return "missing", "not_found", None
    if not isinstance(payload["status"], str) or payload["status"] not in {"shipped", "processing"}:
        return "stop", "malformed_response", None
    if type(payload["eta_days"]) is not int or payload["eta_days"] < 0:
        return "stop", "malformed_response", None
    return "success", "validated_record", {key: payload[key] for key in ("order_id", "found", "status", "eta_days")}

async def run_workflow(client, tool, args, *, emit, max_attempts=MAX_ATTEMPTS,
                       timeout=TIMEOUT_SECONDS, base_delay=BASE_DELAY_SECONDS):
    """Retry explicit transient responses or timeouts only, for allowlisted reads."""
    if type(max_attempts) is not int or not 1 <= max_attempts <= MAX_ATTEMPTS:
        raise ValueError("max_attempts must be between 1 and 3")
    if timeout <= 0 or base_delay < 0:
        raise ValueError("invalid timing policy")
    if tool not in READ_ONLY_TOOLS:
        emit({"event": "stop", "attempt": 0, "reason": "tool_not_allowlisted"})
        return Outcome("stopped", 0, "tool_not_allowlisted")
    if not isinstance(args, dict) or set(args) != {"order_id", "scenario"}:
        emit({"event": "stop", "attempt": 0, "reason": "invalid_arguments"})
        return Outcome("stopped", 0, "invalid_arguments")
    for attempt in range(1, max_attempts + 1):
        emit({"event": "attempt", "attempt": attempt, "max_attempts": max_attempts})
        try:
            # The SDK call itself is timed; this is not a fabricated timeout.
            async with asyncio.timeout(timeout):
                response = await client.call_tool(tool, args)
            action, reason, record = decode(response, args["order_id"])
        except TimeoutError:
            action, reason, record = "retry", "timeout", None
        except Exception:
            # Unknown protocol, transport or implementation failures: fail closed.
            action, reason, record = "stop", "unexpected_failure", None
        emit({"event": "result", "attempt": attempt, "reason": reason})
        if action in ("success", "missing"):
            return Outcome(action, attempt, reason, record)
        if action != "retry":
            emit({"event": "stop", "attempt": attempt, "reason": reason})
            return Outcome("stopped", attempt, reason)
        if attempt == max_attempts:
            emit({"event": "stop", "attempt": attempt, "reason": "retry_budget_exhausted"})
            return Outcome("stopped", attempt, "retry_budget_exhausted")
        delay = base_delay * 2 ** (attempt - 1)
        emit({"event": "backoff", "attempt": attempt, "delay_ms": round(delay * 1000)})
        await asyncio.sleep(delay)
    raise AssertionError("unreachable")

async def run_case(case, *, max_attempts=MAX_ATTEMPTS, emit=print):
    order_id, scenario = CASES[case]
    def event(data):
        emit({"case": case, **data})
    async with connection() as client:
        event({"event": "session", "mcp_sdk": version("mcp"), "transport": "stdio",
               "protocol": str(client.protocol_version), "mode": "deterministic_test_client_no_llm"})
        outcome = await run_workflow(client, "lookup_order_lab",
                    {"order_id": order_id, "scenario": scenario},
                    emit=event, max_attempts=max_attempts)
        event({"event": "final", "status": outcome.status, "attempts": outcome.attempts,
               "reason": outcome.reason, "record": outcome.record})
        return outcome

async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=["all", "compare", *CASES], nargs="?", default="all")
    args = parser.parse_args()
    def emit(event):
        print(json.dumps(event, sort_keys=True), flush=True)
    if args.case == "compare":
        for budget in (1, 3):
            emit({"event": "comparison", "max_attempts": budget, "case": "transient"})
            await run_case("transient", max_attempts=budget, emit=emit)
    else:
        for case in CASES if args.case == "all" else [args.case]:
            await run_case(case, emit=emit)

if __name__ == "__main__":
    asyncio.run(main())
