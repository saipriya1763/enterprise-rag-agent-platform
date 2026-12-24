from pathlib import Path
from fastapi.testclient import TestClient

from backend import main as backend_main


def test_hybrid_rag_endpoint(tmp_path: Path, monkeypatch) -> None:
    db_url = f"sqlite:///{(tmp_path / 'hybrid.db').as_posix()}"
    test_engine = backend_main.build_engine(db_url)
    backend_main.Base.metadata.create_all(bind=test_engine)
    monkeypatch.setattr(backend_main, "engine", test_engine)
    monkeypatch.setattr(backend_main, "SessionLocal", backend_main.sessionmaker(bind=test_engine))

    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "svc.py").write_text("def handle_webhook():\n    return True\n", encoding="utf-8")
    (repo / "notes.md").write_text("# Webhooks\nhandle_webhook is idempotent.\n", encoding="utf-8")

    client = TestClient(backend_main.app)
    ok = client.post(
        "/rag/hybrid-query",
        json={"repo_path": str(repo), "question": "handle_webhook", "top_k": 3},
    )
    assert ok.status_code == 200
    assert ok.json()["refused"] is False
    assert "svc.py:1-2" in ok.json()["citations"]

    bad = client.post(
        "/rag/hybrid-query",
        json={"repo_path": str(tmp_path / "missing_dir"), "question": "handle_webhook"},
    )
    assert bad.status_code == 400
