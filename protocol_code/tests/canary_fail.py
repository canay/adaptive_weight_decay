"""A test that is made to fail.   python tests/canary_fail.py

The test job runs it beside the real tests to show that its summary marks a failing test as failed, with a FAIL line and a non-zero exit
code (protocol Section 17, the failure path of the test job). The job leaves it out of its own result; its exit code follows the real tests."""
import sys

print("FAIL canary: this test fails on purpose", flush=True)
print("failed: 1", flush=True)
sys.exit(1)
