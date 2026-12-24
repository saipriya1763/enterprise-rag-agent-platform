from pathlib import Path
from fastapi.testclient import TestClient

from backend import main as backend_main


def test_lead_batch_endpoint(tmp_path: Path, monkeypatch) -> None:
    db_url = f"sqlite:///{(tmp_path / 'leads.db').as_posix()}"
    test_engine = backend_main.build_engine(db_url)
    backend_main.Base.metadata.create_all(bind=test_engine)
    monkeypatch.setattr(backend_main, "engine", test_engine)
    monkeypatch.setattr(backend_main, "SessionLocal", backend_main.sessionmaker(bind=test_engine))

    client = TestClient(backend_main.app)
    res = client.post(
        "/automation/leads/batch",
        json={
            "organization_id": "org-1",
            "leads": [
                {"email": "cto@corp.io", "company": "Corp AI", "notes": "RAG rollout", "annual_budget_usd": 50000},
                {"email": "cto@corp.io", "company": "Corp AI", "notes": "RAG rollout", "annual_budget_usd": 50000},
                {"email": "invalid", "company": "", "notes": "bad", "annual_budget_usd": 0},
            ],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["processed"] == 2
    assert body["created"] == 1
    assert body["deduplicated"] == 1
    assert body["dead_letters_count"] == 1
