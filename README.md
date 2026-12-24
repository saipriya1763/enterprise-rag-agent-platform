# NEXUS AI

Production-oriented enterprise AI monorepo built with **FastAPI**, **SQLAlchemy / pgvector**, **hybrid AST + Markdown RAG**, **step-budgeted agents**, **idempotent lead automation**, **security guardrails**, and **JSONL observability exports**.

## Verification Snapshot (NEXUS AI API v0.1.0)

- **Pytest suite:** `32` passing tests
- **HTTP routes:** `16` registered endpoints
- **Indexed workspace:** `89` Python files, `1` docs, `144` unique chunks

## Endpoints

| Methods | Path |
| --- | --- |
| `POST` | `/agents/research` |
| `POST` | `/auth/login` |
| `POST` | `/auth/register` |
| `POST` | `/automation/leads/approve` |
| `POST` | `/automation/leads/batch` |
| `GET` | `/docs` |
| `GET` | `/docs/oauth2-redirect` |
| `POST` | `/evals/run` |
| `GET` | `/health` |
| `GET` | `/observability/audit-export` |
| `GET` | `/observability/traces` |
| `GET` | `/openapi.json` |
| `POST` | `/rag/hybrid-query` |
| `POST` | `/rag/query` |
| `GET` | `/redoc` |
| `POST` | `/security/screen` |

## Local Verification (Windows PowerShell)

```powershell
$env:PYTHONPATH = (Get-Location).Path
python -m pytest -v
python -m backend.smoke_cli --repo . --db (Join-Path $env:TEMP "nexus_smoke.db")
python -m backend.readiness_snapshot --repo . --out (Join-Path $env:TEMP "nexus_readiness.json")
```
