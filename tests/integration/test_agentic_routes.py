from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import app


def test_debate_memory_and_sse_stream(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "test_memory.db"
    monkeypatch.setenv("NEXUS_MEMORY_DB", str(db_path))

    client = TestClient(app)

    debate_resp = client.post(
        "/agents/debate",
        json={
            "question": "How should we validate pgvector retrieval?",
            "context": ["database/seeds/pgvector_schema.py defines cosine index"],
            "session_id": "sess-101",
        },
    )
    assert debate_resp.status_code == 200
    debate_data = debate_resp.json()
    assert debate_data["reflection"]["passed"] is True
    assert len(debate_data["positions"]) == 2

    mem_resp = client.get("/memory/sess-101", params={"query": "pgvector"})
    assert mem_resp.status_code == 200
    mem_data = mem_resp.json()
    assert len(mem_data["recent"]) == 2
    assert len(mem_data["recalled"]) >= 1

    with client.stream(
        "GET",
        "/agents/stream",
        params={"question": "Check approval escalation", "session_id": "sess-101"},
    ) as stream_resp:
        assert stream_resp.status_code == 200
        body = "".join(stream_resp.iter_text())
        assert "event: route" in body
        assert "event: debate" in body
        assert "event: done" in body
