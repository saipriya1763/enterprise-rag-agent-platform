from pathlib import Path
from fastapi.testclient import TestClient

from backend import main as backend_main


def test_lead_approve_endpoint_idempotency(tmp_path: Path, monkeypatch) -> None:
    db_url = f"sqlite:///{(tmp_path / 'approve.db').as_posix()}"
    test_engine = backend_main.build_engine(db_url)
    backend_main.Base.metadata.create_all(bind=test_engine)
    monkeypatch.setattr(backend_main, "engine", test_engine)
    monkeypatch.setattr(backend_main, "SessionLocal", backend_main.sessionmaker(bind=test_engine))
    monkeypatch.setattr(backend_main, "approval_queue", backend_main.LeadApprovalQueue())

    client = TestClient(backend_main.app)
    first = client.post(
        "/automation/leads/approve",
        json={
            "external_id": "lead-42",
            "decision": "approved",
            "reviewer": "lead@corp.io",
            "reason": "Budget verified",
            "organization_id": "org-42",
        },
    )
    assert first.status_code == 200
    assert first.json()["idempotent_replay"] is False

    replay = client.post(
        "/automation/leads/approve",
        json={
            "external_id": "lead-42",
            "decision": "rejected",
            "reviewer": "other@corp.io",
            "organization_id": "org-42",
        },
    )
    assert replay.status_code == 200
    assert replay.json()["idempotent_replay"] is True
    assert replay.json()["decision"] == "approved"
