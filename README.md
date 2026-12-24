# Enterprise RAG & Agent Platform

I built **enterprise-rag-agent-platform** to put the core pieces of an enterprise AI backend—hybrid retrieval, agent step budgets, lead automation, guardrails, and audit exports—into one clean, testable FastAPI repo. Instead of stopping at a basic RAG demo, it handles code and documentation together, keeps lead approvals replay-safe, and logs actions as structured JSONL for easy debugging and compliance checks.

## Architecture Overview

- **Hybrid RAG & Evals (`ai_engine/`, `database/`)**: Combines AST-based Python code chunking with Markdown section chunking, content-hash deduplication, grounded refusal when context is weak, and `recall@k` evaluation checks with `pgvector`-ready schema helpers.
- **Agents & Guardrails (`ai_engine/agents/`, `security/`)**: Runs step-budgeted research loops with timeout/failure fallbacks alongside a gateway that redacts PII and screens unsafe prompts before they hit downstream logic.
- **Automation & Observability (`automation/`, `observability/`)**: Processes lead batches with dead-letter accounting and an idempotent approval queue (`POST /automation/leads/approve`), paired with cost/retry tracking and JSONL audit/trace exports.

## API Endpoints

| Method | Path |
| --- | --- |
| `GET` | `/health` |
| `POST` | `/auth/register` |
| `POST` | `/auth/login` |
| `POST` | `/rag/query` |
| `POST` | `/rag/hybrid-query` |
| `POST` | `/evals/run` |
| `POST` | `/security/screen` |
| `POST` | `/agents/research` |
| `POST` | `/automation/leads/batch` |
| `POST` | `/automation/leads/approve` |
| `GET` | `/observability/traces` |
| `GET` | `/observability/audit-export` |
| `POST` | `/agents/debate` |
| `GET` | `/memory/{session_id}` |
| `GET` | `/agents/stream` |

## Current Status

- **Tests:** 35 passing (`unit`, `integration`, `security`, and `end_to_end`)
- **Workspace index:** 89 Python files, 1 doc, 144 unique chunks
- **CI:** GitHub Actions runs `pytest`, the API smoke CLI, and the readiness snapshot on push

## Architecture & Tradeoffs

- **Memory storage:** `ConversationMemory` defaults to SQLite (configurable via `NEXUS_MEMORY_DB` / temp path) for zero-setup local runs and deterministic tests, while `database/` keeps `pgvector`-ready schema helpers for Postgres deployments.
- **Offline & deterministic fallbacks:** Debate, routing, and reflection execute cleanly when external LLM keys are unset so CI and local smoke checks stay reproducible.
- **Streaming vs. batching:** `GET /agents/stream` emits SSE progress frames (`route`, `debate`, `done`) for interactive runs, while `POST /automation/leads/batch` and idempotent approvals handle heavier operational flows.

## Local Verification (PowerShell)

```powershell
$env:PYTHONPATH = (Get-Location).Path
python -m pytest -v
python -m backend.smoke_cli --repo . --db (Join-Path $env:TEMP "nexus_smoke.db")
python -m backend.readiness_snapshot --repo . --out (Join-Path $env:TEMP "nexus_readiness.json")
