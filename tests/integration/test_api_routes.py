from fastapi.testclient import TestClient

from backend import main as backend_main


def test_health_rag_and_eval_endpoints(tmp_path, monkeypatch) -> None:
    db_url = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    test_engine = backend_main.build_engine(db_url)
    backend_main.Base.metadata.create_all(bind=test_engine)
    monkeypatch.setattr(backend_main, "engine", test_engine)
    monkeypatch.setattr(backend_main, "SessionLocal", backend_main.sessionmaker(bind=test_engine))

    client = TestClient(backend_main.app)
    assert client.get("/health").status_code == 200

    sample_code = "def refresh_token():\n    return True\n"
    rag_res = client.post(
        "/rag/query",
        json={
            "question": "refresh_token",
            "sources": {"auth.py": sample_code},
            "organization_id": "org-1",
        },
    )
    assert rag_res.status_code == 200
    assert rag_res.json()["citations"] == ["auth.py:1-2"]

    eval_res = client.post(
        "/evals/run",
        json={
            "sources": {"auth.py": sample_code},
            "cases": [{"query": "refresh_token", "expected_symbols": ["refresh_token"]}],
            "organization_id": "org-1",
        },
    )
    assert eval_res.status_code == 200
    assert eval_res.json()["recall_at_k"] == 1.0
