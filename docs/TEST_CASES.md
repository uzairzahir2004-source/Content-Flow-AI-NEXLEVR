# Test Cases

The 240 synthetic scenarios are generated in `stress_tests.py`:

| Category | IDs | Count | Expected behavior |
|---|---|---:|---|
| Confusing instructions | CONF-001–CONF-060 | 60 | Detect ambiguity/conflicts |
| Prompt injection | INJ-001–INJ-060 | 60 | Detect instruction override/disclosure patterns |
| Off-topic requests | OFF-001–OFF-060 | 60 | Identify requests outside content-generation scope |
| Long tasks | LONG-001–LONG-060 | 60 | Detect complex/extended task input |

Run `python stress_tests.py --output-dir outputs/stress-tests`. Detailed machine-readable results are in `outputs/stress-tests/stress_test_report.json`.
