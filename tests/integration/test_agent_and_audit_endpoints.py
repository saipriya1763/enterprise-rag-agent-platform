from pathlib import Path
from fastapi.testclient import TestClient

from backend import main as backend_main


def test_agent_and_audit_export_endpoints(tmp_path: Path, monkeypatch) -> None:
    db_url = f"sqlite:///{(tmp_path / 'agent_audit.db').as_posix()}"
    test_engine = backend_main.build_engine(db_url)
    backend_main.Base.metadata.create_all(bind=test_engine)
    monkeypatch.setattr(backend_main, "engine", test_engine)
    monkeypatch.setattr(backend_main, "SessionLocal", backend_main.sessionmaker(bind=test_engine))

    client = TestClient(backend_main.app)
    res = client.post(
        "/agents/research",
        json={
            "objective": "Verify retrieval",
            "topics": ["rag", "evals"],
            "max_steps": 2,
            "organization_id": "org-agent",
        },
    )
    assert res.status_code == 200
    assert res.json()["critic_approved"] is True
    assert res.json()["evidence_count"] == 2

    export_res = client.get("/observability/audit-export", params={"organization_id": "org-agent"})
    assert export_res.status_code == 200
    assert "agents.research" in export_res.text
