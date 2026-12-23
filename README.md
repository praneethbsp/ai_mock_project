# Vendor SLA & Security Incident Copilot

Single-container FastAPI app serving a static HTML/JS frontend, deployed to Azure Container Apps.

## Run Steps

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
copy .env.example .env   # fill in GROQ_API_KEY / JINA_API_KEY
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
.\.venv\Scripts\python.exe -m pytest -v backend\tests
```

Docker / deploy:
```powershell
docker build -t copilot . ; docker run -p 8000:8000 --env-file .env copilot
.\deploy.ps1
```

## Source Register
See [docs/source_register.md](docs/source_register.md).

## Failed Attempts
See [docs/failed_attempts.md](docs/failed_attempts.md).

## Contributions

**Member A (AI / Eval):** _TODO — 3 sentences._

**Member B (Backend / Data):** _TODO — 3 sentences._

**Member D (Frontend / Demo):** _TODO — 3 sentences._
