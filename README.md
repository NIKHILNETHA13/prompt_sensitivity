# AIML-141: Language Model Evaluation With Prompt Sensitivity Quantified

Zero-cost, reproducible web platform to evaluate LLMs under controlled prompt variations and measure prompt sensitivity & ranking stability.

## Environment
- Windows 11, system Python 3.10 (no venv/conda), PowerShell
- Verify: `python --version` and `python -c "import sys; print(sys.executable)"`

## Setup
```powershell
cd D:\CAPSTONE\prompt_sensitivity
# deps (install only if missing & approved): python -m pip install -r requirements.txt
copy .env.example .env   # if needed; fill keys, never commit
```

## Run
```powershell
$env:PYTHONPATH='.'
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000 (UI) · http://127.0.0.1:8000/docs (API)

## Tests
```powershell
$env:PYTHONPATH='.'; python -m pytest -q
```

## Status
- Stage 1: Foundation (FastAPI, config/logging, UI shell)
- Stage 2: Dataset management (GSM8K, MMLU-Pro, ARC-Challenge, IFEval)

## Notes
- No fabricated results; real LLM responses only for research. Zero-cost/free-tier only.
- Do not commit `.env` or API keys.
