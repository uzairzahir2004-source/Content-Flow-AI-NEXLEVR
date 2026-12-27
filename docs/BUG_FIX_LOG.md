# Bug Fix Log

## Ollama failures
- Root cause: network, timeout, HTTP, and malformed responses were not consistently translated into actionable errors.
- Fix: explicit connection, timeout, HTTP/model-install, request, malformed-data, and empty-response handling.
- Regression tests: Ollama connection and empty-response tests.

## Search prompt injection
- Root cause: external search text was treated as model context without independent screening.
- Fix: suspicious title/snippet text is detected and replaced; findings are logged.
- Regression tests: prompt-injection detector test.

## Missing stress coverage
- Root cause: tests only covered low-level Ollama, URL, claim, and database behavior.
- Fix: deterministic 240-scenario runner and unit tests.
