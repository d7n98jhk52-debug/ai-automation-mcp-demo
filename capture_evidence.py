"""Run the actual client + tests and retain unmodified stdout/stderr evidence."""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent.resolve()
def run_python(*args):
    return subprocess.run([sys.executable, "-B", *args], cwd=HERE,
                          capture_output=True, text=True, encoding="utf-8",
                          timeout=120)
client = run_python("client.py")
(HERE / "client_stdout.txt").write_text(client.stdout, encoding="utf-8")
(HERE / "client_stderr.txt").write_text(client.stderr, encoding="utf-8")
print(client.stdout, end="")
if client.returncode:
    print(client.stderr, file=sys.stderr)
    sys.exit(client.returncode)

# Parse the genuine multi-record stdout, never substitute expected values.
decoder = json.JSONDecoder()
records, text = [], client.stdout.strip()
while text:
    record, end = decoder.raw_decode(text)
    records.append(record)
    text = text[end:].lstrip()
(HERE / "demo_evidence.json").write_text(
    json.dumps(records, indent=2) + "\n", encoding="utf-8"
)
tests = run_python("-m", "unittest", "-v", "test_demo")
test_log = tests.stdout + tests.stderr
(HERE / "test_results.txt").write_text(test_log, encoding="utf-8")
print(test_log, end="")
(HERE / "execution_status.json").write_text(
    json.dumps({"client_exit_code": client.returncode,
                "tests_exit_code": tests.returncode}, indent=2) + "\n",
    encoding="utf-8"
)
sys.exit(tests.returncode)
