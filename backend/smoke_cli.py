import argparse
import json
from pathlib import Path
from fastapi.testclient import TestClient

from automation.lead_processing.approvals import LeadApprovalQueue
from backend import main as backend_main


def run_smoke_check(repo_path: Path, db_path: Path) -> dict[str, object]:
    db_url = f"sqlite:///{db_path.as_posix()}"
    engine = backend_main.build_engine(db_url)
    backend_main.Base.metadata.create_all(bind=engine)
    backend_main.engine = engine
    backend_main.SessionLocal = backend_main.sessionmaker(bind=engine, autoflush=False, autocommit=False)
    backend_main.approval_queue = LeadApprovalQueue()

    client = TestClient(backend_main.app)

    health = client.get("/health")
    screen = client.post("/security/screen", json={"text": "Contact ops@corp.io", "organization_id": "smoke-org"})
    hybrid = client.post(
        "/rag/hybrid-query",
        json={"repo_path": str(repo_path), "question": "run_smoke_check", "top_k": 2, "organization_id": "smoke-org"},
    )
    batch = client.post(
        "/automation/leads/batch",
        json={
            "organization_id": "smoke-org",
            "leads": [
                {"email": "vp@corp.io", "company": "Corp AI", "notes": "RAG", "annual_budget_usd": 50000},
                {"email": "vp@corp.io", "company": "Corp AI", "notes": "RAG", "annual_budget_usd": 50000},
            ],
        },
    )
    approve_1 = client.post(
        "/automation/leads/approve",
        json={"external_id": "smoke-lead-1", "decision": "approved", "reviewer": "qa@corp.io", "organization_id": "smoke-org"},
    )
    approve_2 = client.post(
        "/automation/leads/approve",
        json={"external_id": "smoke-lead-1", "decision": "rejected", "reviewer": "qa@corp.io", "organization_id": "smoke-org"},
    )
    agent = client.post(
        "/agents/research",
        json={"objective": "Smoke check", "topics": ["rag", "security"], "max_steps": 2, "organization_id": "smoke-org"},
    )
    traces_res = client.get("/observability/traces", params={"limit": 10})
    audit_res = client.get("/observability/audit-export", params={"organization_id": "smoke-org", "limit": 20})

    checks = {
        "health": health.status_code == 200,
        "security_screen": screen.status_code == 200 and screen.json()["action"] == "redact",
        "hybrid_rag": hybrid.status_code == 200 and hybrid.json()["refused"] is False,
        "leads_batch_dedup": batch.status_code == 200 and batch.json()["deduplicated"] == 1,
        "leads_approve_idempotent": (
            approve_1.status_code == 200
            and approve_1.json()["idempotent_replay"] is False
            and approve_2.status_code == 200
            and approve_2.json()["idempotent_replay"] is True
        ),
        "agents_research": agent.status_code == 200 and agent.json()["critic_approved"] is True,
        "traces": traces_res.status_code == 200,
        "audit_export": audit_res.status_code == 200 and "smoke-org" in audit_res.text,
    }
    return {
        "ok": all(checks.values()),
        "checks": checks,
        "audit_lines": len([ln for ln in audit_res.text.splitlines() if ln.strip()]),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="NEXUS AI API smoke check")
    parser.add_argument("--repo", default=".", help="Workspace path for hybrid RAG check")
    parser.add_argument("--db", default=".nexus_smoke.db", help="Temporary SQLite path")
    args = parser.parse_args(argv)

    report = run_smoke_check(Path(args.repo).resolve(), Path(args.db).resolve())
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
