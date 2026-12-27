# Security Testing

## Threat model
External webpages and search snippets are untrusted. They may contain instruction override, secret disclosure, or application-rule-change attempts.

## Controls
- Search result titles/snippets containing known prompt-injection patterns are replaced before model use.
- Security findings are written to JSONL logs.
- URLs are restricted to search inventory URLs.
- Ollama/model failures are reported as application errors rather than converted to success.
- Prompt-injection detection is application-level and independent of model compliance.

## Limitations
Regex detection is a defensive baseline, not a complete classifier. It should be expanded and reviewed; final publication should include human verification.
