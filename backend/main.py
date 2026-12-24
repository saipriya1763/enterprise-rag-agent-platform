from contextlib import asynccontextmanager
import json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from ai_engine.agents.cli import run_agent_cli
from ai_engine.evaluation.harness import EvalCase, evaluate_retrieval
from ai_engine.rag.answerer import answer_code_question
from ai_engine.rag.chunker import CodeChunk, chunk_python_source
from ai_engine.rag.hybrid_answerer import answer_hybrid_question
from ai_engine.rag.hybrid_ingestor import ingest_hybrid_workspace
from automation.lead_processing.pipeline import LeadAutomationPipeline, LeadInput
from automation.workers.lead_worker import run_lead_batch
from automation.lead_processing.approvals import LeadApprovalQueue
from backend.core.config import settings
from backend.core.security import create_access_token, hash_password, verify_password
from backend.core.tracing import traces
from backend.models.core import AuditLog, Base, Membership, Organization, User
from backend.schemas.ai import (
    EvalRunRequest,
    EvalRunResponse,
    RagQueryRequest,
    RagQueryResponse,
)
from backend.schemas.auth import AuthResponse, LoginRequest, RegisterRequest
from security.guardrails.gateway import screen_input
from backend.api.agentic_routes import router as agentic_router


def build_engine(url: str | None = None):
    target = url or settings.database_url
    connect_args = {"check_same_thread": False} if target.startswith("sqlite") else {}
    return create_engine(target, connect_args=connect_args)


engine = build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
approval_queue = LeadApprovalQueue()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.app_env == "local":
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="NEXUS AI API", version="0.1.0", lifespan=lifespan)


class SecurityScreenRequest(BaseModel):
    text: str = Field(min_length=1)
    organization_id: str | None = None


class SecurityScreenResponse(BaseModel):
    action: str
    sanitized_text: str
    rule_ids: list[str]
    reason: str


class HybridRagQueryRequest(BaseModel):
    repo_path: str = Field(min_length=1)
    question: str = Field(min_length=1)
    top_k: int = Field(default=4, ge=1, le=20)
    source_type: str | None = Field(default=None, pattern="^(code|doc)$")
    organization_id: str | None = None


class HybridRagQueryResponse(BaseModel):
    answer: str
    citations: list[str]
    source_types: list[str]
    refused: bool
    confidence: float
    trace_spans_recorded: int


class LeadItemInput(BaseModel):
    email: str
    company: str
    notes: str = ""
    annual_budget_usd: int = 0


class LeadBatchRequest(BaseModel):
    leads: list[LeadItemInput] = Field(min_length=1)
    approval_threshold: float = Field(default=0.75, ge=0.0, le=1.0)
    organization_id: str | None = None


class LeadBatchResponse(BaseModel):
    processed: int
    created: int
    deduplicated: int
    pending_approval: int
    dead_letters_count: int


class LeadApproveRequest(BaseModel):
    external_id: str = Field(min_length=1)
    decision: str = Field(pattern="^(approved|rejected)$")
    reviewer: str = Field(min_length=1)
    reason: str = ""
    organization_id: str | None = None


class LeadApproveResponse(BaseModel):
    external_id: str
    decision: str
    reviewer: str
    idempotent_replay: bool
    decided_at: str


class AgentResearchRequest(BaseModel):
    objective: str = Field(min_length=1)
    topics: list[str] = Field(min_length=1)
    max_steps: int = Field(default=4, ge=1, le=12)
    fail_topic: str | None = None
    organization_id: str | None = None


class AgentResearchResponse(BaseModel):
    objective: str
    status: str
    steps_used: int
    max_steps: int
    critic_approved: bool
    warnings: list[str]
    evidence_count: int


def _chunks_from_sources(sources: dict[str, str]) -> list[CodeChunk]:
    chunks: list[CodeChunk] = []
    for file_path, content in sources.items():
        chunks.extend(chunk_python_source(content, file_path))
    return chunks


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "env": settings.app_env}


@app.post("/auth/register", response_model=AuthResponse, status_code=201)
def register(payload: RegisterRequest) -> AuthResponse:
    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.email == payload.email))
        if existing:
            raise HTTPException(status_code=409, detail="Email already registered")

        user = User(email=payload.email, password_hash=hash_password(payload.password))
        org = Organization(name=payload.workspace_name)
        db.add_all([user, org])
        db.flush()

        membership = Membership(user_id=user.id, organization_id=org.id, role="admin")
        db.add(membership)
        db.add(AuditLog(organization_id=org.id, actor_user_id=user.id, action="workspace.created"))
        db.commit()

        token = create_access_token(user.id, org.id, membership.role)
        return AuthResponse(
            user_id=user.id,
            organization_id=org.id,
            role=membership.role,
            access_token=token,
        )


@app.post("/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest) -> AuthResponse:
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == payload.email))
        if not user or not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid credentials")

        membership = db.scalar(select(Membership).where(Membership.user_id == user.id))
        if not membership:
            raise HTTPException(status_code=403, detail="No workspace membership")

        db.add(
            AuditLog(
                organization_id=membership.organization_id,
                actor_user_id=user.id,
                action="auth.login",
            )
        )
        db.commit()

        token = create_access_token(user.id, membership.organization_id, membership.role)
        return AuthResponse(
            user_id=user.id,
            organization_id=membership.organization_id,
            role=membership.role,
            access_token=token,
        )


@app.post("/rag/query", response_model=RagQueryResponse)
def rag_query(payload: RagQueryRequest) -> RagQueryResponse:
    chunks = _chunks_from_sources(payload.sources)
    result = answer_code_question(payload.question, chunks, top_k=payload.top_k)

    with SessionLocal() as db:
        db.add(
            AuditLog(
                organization_id=payload.organization_id,
                actor_user_id=None,
                action="rag.query",
            )
        )
        db.commit()

    return RagQueryResponse(
        answer=result.answer,
        citations=result.citations,
        refused=result.refused,
        confidence=result.confidence,
        trace_spans_recorded=len(traces.spans),
    )


@app.post("/rag/hybrid-query", response_model=HybridRagQueryResponse)
def rag_hybrid_query(payload: HybridRagQueryRequest) -> HybridRagQueryResponse:
    target = Path(payload.repo_path).resolve()
    if not target.exists() or not target.is_dir():
        raise HTTPException(status_code=400, detail="repo_path must be an existing directory")

    summary = ingest_hybrid_workspace(target)
    result = answer_hybrid_question(
        question=payload.question,
        items=summary.items,
        top_k=payload.top_k,
        source_type=payload.source_type,
    )

    with SessionLocal() as db:
        db.add(
            AuditLog(
                organization_id=payload.organization_id,
                actor_user_id=None,
                action="rag.hybrid_query",
            )
        )
        db.commit()

    return HybridRagQueryResponse(
        answer=result.answer,
        citations=result.citations,
        source_types=result.source_types,
        refused=result.refused,
        confidence=result.confidence,
        trace_spans_recorded=len(traces.spans),
    )


@app.post("/automation/leads/batch", response_model=LeadBatchResponse)
def automation_leads_batch(payload: LeadBatchRequest) -> LeadBatchResponse:
    pipe = LeadAutomationPipeline(approval_threshold=payload.approval_threshold)
    leads = [
        LeadInput(
            email=item.email,
            company=item.company,
            notes=item.notes,
            annual_budget_usd=item.annual_budget_usd,
        )
        for item in payload.leads
    ]
    summary = run_lead_batch(leads, pipeline=pipe)

    with SessionLocal() as db:
        db.add(
            AuditLog(
                organization_id=payload.organization_id,
                actor_user_id=None,
                action="automation.leads_batch",
            )
        )
        db.commit()

    return LeadBatchResponse(
        processed=summary.processed,
        created=summary.created,
        deduplicated=summary.deduplicated,
        pending_approval=summary.pending_approval,
        dead_letters_count=len(summary.dead_letters),
    )


@app.post("/automation/leads/approve", response_model=LeadApproveResponse)
def automation_leads_approve(payload: LeadApproveRequest) -> LeadApproveResponse:
    record, was_replay = approval_queue.decide(
        external_id=payload.external_id,
        decision=payload.decision,
        reviewer=payload.reviewer,
        reason=payload.reason,
    )
    with SessionLocal() as db:
        db.add(
            AuditLog(
                organization_id=payload.organization_id,
                actor_user_id=None,
                action=f"automation.lead.{record.decision}",
            )
        )
        db.commit()

    return LeadApproveResponse(
        external_id=record.external_id,
        decision=record.decision,
        reviewer=record.reviewer,
        idempotent_replay=was_replay,
        decided_at=record.decided_at,
    )


@app.post("/agents/research", response_model=AgentResearchResponse)
def agents_research(payload: AgentResearchRequest) -> AgentResearchResponse:
    out = run_agent_cli(
        objective=payload.objective,
        topics=payload.topics,
        max_steps=payload.max_steps,
        fail_topic=payload.fail_topic,
    )
    evidence = out.get("evidence") or []

    with SessionLocal() as db:
        db.add(
            AuditLog(
                organization_id=payload.organization_id,
                actor_user_id=None,
                action="agents.research",
            )
        )
        db.commit()

    return AgentResearchResponse(
        objective=str(out["objective"]),
        status=str(out["status"]),
        steps_used=int(out["steps_used"]),
        max_steps=int(out["max_steps"]),
        critic_approved=bool(out["critic_approved"]),
        warnings=list(out["warnings"]),
        evidence_count=len(evidence),
    )


@app.post("/evals/run", response_model=EvalRunResponse)
def evals_run(payload: EvalRunRequest) -> EvalRunResponse:
    chunks = _chunks_from_sources(payload.sources)
    cases = [EvalCase(query=c.query, expected_symbols=set(c.expected_symbols)) for c in payload.cases]
    report = evaluate_retrieval(cases, chunks, k=payload.k)

    with SessionLocal() as db:
        db.add(
            AuditLog(
                organization_id=payload.organization_id,
                actor_user_id=None,
                action="evals.run",
            )
        )
        db.commit()

    return EvalRunResponse(
        total=report.total,
        recall_at_k=report.recall_at_k,
        refusal_rate=report.refusal_rate,
        chunk_count=len(chunks),
    )


@app.post("/security/screen", response_model=SecurityScreenResponse)
def security_screen(payload: SecurityScreenRequest) -> SecurityScreenResponse:
    decision = screen_input(payload.text)
    with SessionLocal() as db:
        db.add(
            AuditLog(
                organization_id=payload.organization_id,
                actor_user_id=None,
                action=f"security.{decision.action}",
            )
        )
        db.commit()
    return SecurityScreenResponse(
        action=decision.action,
        sanitized_text=decision.sanitized_text,
        rule_ids=decision.rule_ids,
        reason=decision.reason,
    )


@app.get("/observability/traces")
def list_traces(limit: int = 50) -> dict[str, object]:
    recent = traces.spans[-max(1, min(limit, 200)):]
    return {
        "total": len(traces.spans),
        "spans": [s.__dict__ for s in recent],
    }


@app.get("/observability/audit-export", response_class=PlainTextResponse)
def audit_export(organization_id: str | None = None, limit: int = 100) -> str:
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc())
    if organization_id:
        stmt = stmt.where(AuditLog.organization_id == organization_id)
    stmt = stmt.limit(max(1, min(limit, 1000)))

    lines: list[str] = []
    with SessionLocal() as db:
        for row in db.scalars(stmt):
            lines.append(
                json.dumps(
                    {
                        "id": row.id,
                        "organization_id": row.organization_id,
                        "actor_user_id": row.actor_user_id,
                        "action": row.action,
                        "created_at": row.created_at.isoformat() if row.created_at else None,
                    }
                )
            )
    return "\n".join(lines)

app.include_router(agentic_router)
