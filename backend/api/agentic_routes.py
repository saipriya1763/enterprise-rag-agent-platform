from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from ai_engine.agents.debate import run_multi_agent_debate
from ai_engine.agents.tool_registry import route_model_by_complexity
from ai_engine.evaluation.reflection import run_self_reflection
from ai_engine.memory.conversation_memory import ConversationMemory

router = APIRouter(tags=["agentic"])


def _memory_db_path() -> Path:
    configured = os.environ.get("NEXUS_MEMORY_DB")
    if configured:
        return Path(configured)
    return Path(tempfile.gettempdir()) / "nexus_memory.db"


class DebateRequest(BaseModel):
    question: str = Field(..., min_length=1)
    context: list[str] = Field(default_factory=list)
    session_id: str | None = None
    max_cost_tier: str = "medium"


@router.post("/agents/debate")
def agents_debate(payload: DebateRequest) -> dict[str, Any]:
    routing = route_model_by_complexity(payload.question, max_cost_tier=payload.max_cost_tier)
    debate = run_multi_agent_debate(payload.question, payload.context)
    reflected = run_self_reflection(
        draft=debate.consensus,
        required_keywords=["evidence"] if payload.context else ["approval"],
        max_iterations=2,
    )

    if payload.session_id:
        mem = ConversationMemory(db_path=_memory_db_path())
        mem.add(payload.session_id, "user", payload.question)
        mem.add(payload.session_id, "assistant", reflected.final_answer)

    return {
        "question": debate.question,
        "rounds": debate.rounds,
        "confidence": debate.confidence,
        "critique": debate.critique,
        "consensus": debate.consensus,
        "positions": [
            {
                "agent": p.agent,
                "proposal": p.proposal,
                "confidence": p.confidence,
            }
            for p in debate.positions
        ],
        "reflection": {
            "final_answer": reflected.final_answer,
            "passed": reflected.passed,
            "iterations": reflected.iterations,
            "critique": reflected.critique,
        },
        "routing": routing,
        "metadata": debate.metadata,
    }


@router.get("/memory/{session_id}")
def get_session_memory(
    session_id: str,
    query: str | None = Query(default=None),
    top_k: int = Query(default=3, ge=1, le=20),
) -> dict[str, Any]:
    mem = ConversationMemory(db_path=_memory_db_path())
    recent = [
        {"role": item.role, "content": item.content, "score": item.score}
        for item in mem.get_recent(session_id)
    ]
    recalled = (
        [
            {"role": item.role, "content": item.content, "score": item.score}
            for item in mem.recall(session_id, query=query, top_k=top_k)
        ]
        if query
        else []
    )
    return {
        "session_id": session_id,
        "recent": recent,
        "recalled": recalled,
    }


@router.get("/agents/stream")
def stream_agent_execution(
    question: str = Query(..., min_length=1),
    session_id: str | None = Query(default=None),
    max_cost_tier: str = Query(default="medium"),
) -> StreamingResponse:
    def event_generator():
        routing = route_model_by_complexity(question, max_cost_tier=max_cost_tier)
        yield f"event: route\ndata: {json.dumps(routing)}\n\n"

        debate = run_multi_agent_debate(question, context=[])
        yield (
            "event: debate\n"
            f"data: {json.dumps({'confidence': debate.confidence, 'critique': debate.critique})}\n\n"
        )

        reflected = run_self_reflection(
            draft=debate.consensus,
            required_keywords=["approval"],
            max_iterations=2,
        )
        if session_id:
            mem = ConversationMemory(db_path=_memory_db_path())
            mem.add(session_id, "user", question)
            mem.add(session_id, "assistant", reflected.final_answer)

        yield (
            "event: done\n"
            f"data: {json.dumps({'final_answer': reflected.final_answer, 'passed': reflected.passed})}\n\n"
        )

    return StreamingResponse(event_generator(), media_type="text/event-stream")
