import json
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.models.core import AuditLog, Base
from observability.tracing.audit_exporter import export_audit_logs_jsonl


def test_export_audit_logs_jsonl(tmp_path: Path) -> None:
    db_path = tmp_path / "audit.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)

    with Session() as db:
        db.add_all(
            [
                AuditLog(organization_id="org-1", actor_user_id="u-1", action="rag.query"),
                AuditLog(organization_id="org-2", actor_user_id="u-2", action="auth.login"),
            ]
        )
        db.commit()

    out_file = tmp_path / "org1_audit.jsonl"
    exported = export_audit_logs_jsonl(out_file, database_url=db_url, organization_id="org-1")
    assert exported == 1
    row = json.loads(out_file.read_text(encoding="utf-8").splitlines()[0])
    assert row["organization_id"] == "org-1"
    assert row["action"] == "rag.query"
