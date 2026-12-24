import argparse
import json
from pathlib import Path
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from backend.core.config import settings
from backend.models.core import AuditLog


def export_audit_logs_jsonl(
    output_path: Path,
    database_url: str | None = None,
    organization_id: str | None = None,
    limit: int = 200,
) -> int:
    url = database_url or settings.database_url
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, connect_args=connect_args)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    stmt = select(AuditLog).order_by(AuditLog.created_at.desc())
    if organization_id:
        stmt = stmt.where(AuditLog.organization_id == organization_id)
    stmt = stmt.limit(max(1, min(limit, 5000)))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with Session() as db, output_path.open("w", encoding="utf-8") as fh:
        for row in db.scalars(stmt):
            payload = {
                "id": row.id,
                "organization_id": row.organization_id,
                "actor_user_id": row.actor_user_id,
                "action": row.action,
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            fh.write(json.dumps(payload, default=str) + "\n")
            count += 1
    return count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export NEXUS AI audit logs to JSONL")
    parser.add_argument("--out", required=True, help="Output JSONL path")
    parser.add_argument("--org-id", default=None, help="Optional organization filter")
    parser.add_argument("--limit", type=int, default=200, help="Max rows to export")
    args = parser.parse_args(argv)

    exported = export_audit_logs_jsonl(
        output_path=Path(args.out),
        organization_id=args.org_id,
        limit=args.limit,
    )
    print(json.dumps({"exported": exported, "out": args.out}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
