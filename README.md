# ContentFlow AI — Free Local Multi-Agent System

ContentFlow AI coordinates Planner, Researcher, Writer, and Reviewer agents to
produce a weekly content package. It uses Ollama for local generation and
DuckDuckGo for free web research. No paid AI API key is required.

## Features

- Weekly content plan
- DuckDuckGo research with source links
- Blog, three social posts, and newsletter draft
- Reviewer report and revised pack
- SQLite run/tool-call records
- Markdown and Word outputs
- Streamlit dashboard
- Timestamped JSONL activity log
- Saved-run history in SQLite
- Deterministic URL and claim-grounding screens
- Markdown and Word downloads

## Requirements

- Windows 11 or compatible OS
- Python 3.10+
- [Ollama](https://ollama.com/)
- Internet access for web research

## Setup

```powershell
cd "<project-folder>"
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
ollama serve
```

In another terminal, pull a model:

```powershell
ollama pull qwen3:0.6b
```

The default is the small `qwen3:0.6b` variant, suitable for machines with
limited RAM. Hardware permitting, larger Qwen3 variants can be selected instead.

## Run the dashboard

```powershell
streamlit run app.py
```

## Run from the command line

```powershell
python main.py --brand "Your Brand" --business "Your business" --audience "Your audience" --theme "Your theme"
```

Optional arguments include `--model` and `--ollama-url`.

## Outputs

The `outputs` folder contains:

- `01_plan.md`
- `02_research.md`
- `03_writer_draft.md`
- `04_review_and_final.md`
- `05_unsupported_claim_report.md`
- `final_content_pack.md`
- `final_content_pack.docx` (when python-docx is installed)
- `tool_logs.jsonl`

SQLite data is stored in `contentflow.db`.

## Saved run history

Completed runs are stored in SQLite and can be browsed from the Streamlit
sidebar. The dashboard provides Markdown and Word downloads for a new run and
saved Plan, Research, Draft, Review, and unsupported-claim views for prior runs.

## Testing

Run the automated test suite from the project directory:

```powershell
python -m unittest -v
python -m compileall -q .
```

Run the 240-scenario synthetic stress suite:

```powershell
python stress_tests.py --output-dir outputs/stress-tests
```

The unit suite covers Ollama request/response behavior, actionable Ollama
connection errors, prompt-injection and request classification, source URL
sanitization, deterministic claim screening, and SQLite run-history
schema/storage. Stress tests are deterministic application-classification
checks, not a guarantee of live model quality.

Additional documentation is in `docs/`, including the audit, architecture,
security testing, stress report, test cases, bug log, user guide, and final
completion report.

## Architecture

```text
Streamlit CLI
    |
    v
Planner -> Researcher -> Writer -> Reviewer
              |                |
        DuckDuckGo         Ollama
              |
              v
SQLite + JSONL logs + Markdown/Word outputs
```

## Limitations

- Ollama hardware and model quality affect output.
- DuckDuckGo availability and result quality vary.
- Search snippets are not proof that a source supports every claim.
- Source availability does not guarantee accuracy.
- AI review and source extraction require human verification.
- This system is for text generation; publishing integrations are not included.

## Independent-use and brand note

The included examples can be independent brand samples. Verify source pages,
product details, dates, and claims before publication and do not imply brand
endorsement unless authorized.
