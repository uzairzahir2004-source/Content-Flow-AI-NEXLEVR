# Requirements Mapping

| Requirement | Implementation | Test/evidence | Status |
|---|---|---|---|
| Planner, researcher, writer, reviewer workflow | `contentflow.run_workflow` and prompts | Live CLI workflow completed | Verified |
| Confusing instructions | `classify_request` | Unit + 60 synthetic cases | Verified at classifier level |
| Prompt injection / external untrusted content | Regex detection and search title/snippet sanitization | Unit + 60 synthetic cases | Partially verified |
| Off-topic requests | `classify_request` patterns | Unit + 60 synthetic cases | Verified at classifier level |
| Very long tasks | Synthetic classification and existing workflow staging | 60 synthetic cases | Partially verified; no live 7-day/multi-audience workflow benchmark |
| Ollama error handling | Explicit connection, timeout, HTTP, malformed, and empty response handling | Unit and live API checks | Verified |
| URL allow-listing | `sanitize_source_urls` | Unit tests | Verified |
| SQLite/history | `init_db`, `list_runs`, workflow storage | Unit tests | Verified |
| Streamlit startup/dashboard | `app.py` | HTTP 200 startup check | Startup verified; browser interaction not automated |
| 240 synthetic scenarios | `stress_tests.py` | 240/240 pass | Verified |
| Live Ollama | Ollama API | installed `qwen3:0.6b`, API wrapper returned API_OK | Verified |
| Live full workflow | `main.py` / `run_workflow` | CLI run completed | Verified |
| Application-level secret scan/log review | `.gitignore`, code review | No independent secret scanner; manual review | Partially verified |
| Complete browser/dashboard interaction | Streamlit app | HTTP/startup only | Not fully browser-automated |
