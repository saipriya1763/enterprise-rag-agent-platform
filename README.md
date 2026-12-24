# Enterprise RAG & Agent Platform

I built **enterprise-rag-agent-platform** to put the core pieces of an enterprise AI backend—hybrid retrieval, agent step budgets, multi-agent debate, conversational memory, lead automation, guardrails, and audit exports—into one clean, testable FastAPI repo. Instead of stopping at a basic RAG demo, it handles code and documentation together, keeps lead approvals replay-safe, streams agent execution over SSE, and logs actions as structured JSONL for debugging and compliance checks.

## Architecture Overview

- **Hybrid RAG & Evals (`ai_engine/`, `database/`)**: Combines AST-based Python code chunking with Markdown section chunking, content-hash deduplication, grounded refusal when context is weak, and `recall@k` evaluation checks with `pgvector`-ready schema helpers.
- **Agents, Debate, Memory & Reflection (`ai_engine/agents/`, `ai_engine/memory/`, `ai_engine/evaluation/`)**: Includes step-budgeted research loops, a proposer/critic/aggregator multi-agent debate pipeline, a dynamic permission-scoped tool registry with complexity-based cost routing, SQLite-backed session memory (`get_recent` + keyword `recall`), and a self-reflection loop.
- **Guardrails, Automation & Observability (`security/`, `automation/`, `observability/`)**: Screens unsafe prompts and redacts PII, processes lead batches with dead-letter accounting and an idempotent approval queue (`POST /automation/leads/approve`), and exports cost/retry traces and audit logs as JSONL.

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
| `POST` | `/agents/debate` |
| `GET` | `/memory/{session_id}` |
| `GET` | `/agents/stream` |
| `POST` | `/automation/leads/batch` |
| `POST` | `/automation/leads/approve` |
| `GET` | `/observability/traces` |
| `GET` | `/observability/audit-export` |

## Current Status

- **Tests:** 35 passing (`unit`, `integration`, `security`, and `end_to_end`)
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
