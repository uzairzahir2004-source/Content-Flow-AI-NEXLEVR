# Project Architecture

## Workflow
Streamlit/CLI -> request validation -> Planner -> Researcher -> Writer -> Reviewer -> outputs and SQLite history.

## Components
- `contentflow.py`: workflow, Ollama/requests integration, search, logging, database, deterministic grounding screen, and application-level defenses.
- `app.py`: Streamlit dashboard and saved-run views.
- `main.py`: command-line entry point.
- `stress_tests.py`: deterministic synthetic 240-case runner.

## Data flow
Brief and configuration are sent to the Planner. Search inventory is screened and supplied to Researcher. Writer uses plan/research, Reviewer produces feedback/revision, and outputs are stored as Markdown/Word plus SQLite/JSONL records.

## External boundaries
Ollama and search are external/local services. Search material is untrusted and URL inventory is allow-listed. Ollama/model errors are surfaced to callers.
