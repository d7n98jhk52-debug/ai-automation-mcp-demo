"""Integration with real independent SDK subprocesses, plus policy unit tests."""
import unittest
from resilient_client import run_case, run_workflow

class ResilienceTests(unittest.IsolatedAsyncioTestCase):
    async def case(self, name):
        events = []
        result = await run_case(name, emit=events.append)
        return result, events

    async def test_success(self):
        r, _ = await self.case("success")
        self.assertEqual((r.status, r.attempts, r.record["eta_days"]), ("success", 1, 2))

    async def test_missing_is_terminal_not_failure(self):
        r, events = await self.case("missing")
        self.assertEqual((r.status, r.attempts, r.record), ("missing", 1, None))
        self.assertNotIn("backoff", [e["event"] for e in events])

    async def test_invalid_is_not_retried(self):
        r, _ = await self.case("invalid")
        self.assertEqual((r.status, r.attempts, r.reason), ("stopped", 1, "tool_error"))

    async def test_transient_recovers_with_exponential_backoff(self):
        r, events = await self.case("transient")
        self.assertEqual((r.status, r.attempts), ("success", 3))
        self.assertEqual([e["delay_ms"] for e in events if e["event"] == "backoff"], [100, 200])
        self.assertEqual([e["reason"] for e in events if e["event"] == "result"],
                         ["temporarily_unavailable", "temporarily_unavailable", "validated_record"])

    async def test_unavailable_exhausts_retry_budget(self):
        r, events = await self.case("unavailable")
        self.assertEqual((r.status, r.attempts, r.reason, r.record),
                         ("stopped", 3, "retry_budget_exhausted", None))
        self.assertEqual([e["delay_ms"] for e in events if e["event"] == "backoff"], [100, 200])

    async def test_actual_timeout_is_bounded(self):
        r, events = await self.case("timeout")
        self.assertEqual((r.status, r.attempts, r.reason), ("stopped", 3, "retry_budget_exhausted"))
        self.assertEqual([e["reason"] for e in events if e["event"] == "result"], ["timeout"] * 3)

    async def test_malformed_is_not_retried(self):
        r, _ = await self.case("malformed")
        self.assertEqual((r.status, r.attempts, r.reason, r.record),
                         ("stopped", 1, "malformed_response", None))

    async def test_unknown_or_mutating_tool_blocked_before_call(self):
        # No client supplied: passing the test proves no invocation occurred.
        events = []
        r = await run_workflow(None, "charge_card", {}, emit=events.append)
        self.assertEqual((r.status, r.attempts, r.reason), ("stopped", 0, "tool_not_allowlisted"))

    async def test_one_attempt_comparison(self):
        r = await run_case("transient", max_attempts=1, emit=lambda e: None)
        self.assertEqual((r.status, r.attempts, r.reason), ("stopped", 1, "retry_budget_exhausted"))

if __name__ == "__main__":
    unittest.main(verbosity=2)
