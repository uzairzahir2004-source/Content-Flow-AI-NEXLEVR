# User Guide

## Run
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
ollama serve
```
In another terminal:
```powershell
ollama pull qwen3:0.6b
streamlit run app.py
```

## Use
Enter brand, business, target audience, and theme, then generate. The dashboard shows final pack, plan, research, draft, review, unsupported claims, downloads, saved history, and synthetic stress tests.

## Troubleshooting
- Ollama unavailable: start `ollama serve` and confirm the configured URL.
- Model missing: run `ollama pull <model>`.
- Search unavailable: the workflow records search errors and continues based on available evidence.
