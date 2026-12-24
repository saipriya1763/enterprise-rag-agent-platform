from fastapi.testclient import TestClient
from backend import main as backend_main


def test_security_and_traces_endpoints(tmp_path, monkeypatch) -> None:
    db_url = f"sqlite:///{(tmp_path / 'sec.db').as_posix()}"
    test_engine = backend_main.build_engine(db_url)
    backend_main.Base.metadata.create_all(bind=test_engine)
    monkeypatch.setattr(backend_main, "engine", test_engine)
    monkeypatch.setattr(backend_main, "SessionLocal", backend_main.sessionmaker(bind=test_engine))

    client = TestClient(backend_main.app)
    res = client.post("/security/screen", json={"text": "Email me at dev@corp.io"})
    assert res.status_code == 200
    assert res.json()["action"] == "redact"

    traces_res = client.get("/observability/traces")
    assert traces_res.status_code == 200
    assert "spans" in traces_res.json()
