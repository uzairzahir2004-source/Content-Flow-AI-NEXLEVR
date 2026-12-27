# Stress-Test Report

## Methodology
`stress_tests.py` generates 240 deterministic synthetic scenarios: 60 each for confusing instructions, prompt injection, off-topic requests, and long tasks. The runner evaluates independent application-level classifiers and writes JSON and Markdown reports.

## Execution
Run:

```powershell
python stress_tests.py --output-dir outputs/stress-tests
```

Results are written to `outputs/stress-tests/STRESS_TEST_REPORT.md` and `outputs/stress-tests/stress_test_report.json`.

## Interpretation
These tests validate routing/security behavior and scenario reproducibility. They are not evidence that every Ollama model response is correct or secure. Real Ollama integration tests remain separate and require a running Ollama service and installed model.

## Executed evidence
- 2026-12-26: 240/240 synthetic scenarios passed in `stress_tests.py`.
- Unit suite: 11/11 tests passed under `python -m unittest discover -v`.
- A live Ollama API call through `contentflow.ollama_generate` succeeded with `qwen3:0.6b`.
- A live CLI workflow completed and wrote a final output pack.
- Streamlit startup was verified over HTTP with status 200 using the repository's available outer virtual environment.

## Before-and-after
The original repository had 6 passing unit tests and no executable adversarial stress runner, so an original 240-case before baseline cannot be reproduced. The improved implementation has 11 unit tests and 240 deterministic synthetic cases passing. This does not establish that every model response is correct or secure.
