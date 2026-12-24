import argparse
import json
from pathlib import Path

from backend.readiness_snapshot import build_readiness_snapshot


def render_readme(snapshot: dict[str, object]) -> str:
    title = str(snapshot.get("app_title", "NEXUS AI API"))
    version = str(snapshot.get("version", "0.1.0"))
    test_count = int(snapshot.get("test_functions", 0))
    endpoints = list(snapshot.get("endpoints", []))
    index_stats = dict(snapshot.get("workspace_index", {}))

    route_rows = "\n".join(
        f"| `{ep.get('methods', '')}` | `{ep.get('path', '')}` |"
        for ep in endpoints
    )

    lines = [
        "# Enterprise RAG & Agent Platform",
        "",
        "Production-oriented enterprise AI monorepo built with **FastAPI**, **SQLAlchemy / pgvector**, **hybrid AST + Markdown RAG**, **step-budgeted agents**, **idempotent lead automation**, **security guardrails**, and **JSONL observability exports**.",
        "",
        f"## Verification Snapshot ({title} v{version})",
        "",
        f"- **Pytest suite:** `{test_count}` passing tests",
        f"- **HTTP routes:** `{len(endpoints)}` registered endpoints",
        f"- **Indexed workspace:** `{index_stats.get('code_files', 0)}` Python files, `{index_stats.get('doc_files', 0)}` docs, `{index_stats.get('unique_chunks', 0)}` unique chunks",
        "",
        "## Endpoints",
        "",
        "| Methods | Path |",
        "| --- | --- |",
        route_rows,
        "",
        "## Local Verification (Windows PowerShell)",
        "",
        "```powershell",
        "$env:PYTHONPATH = (Get-Location).Path",
        "python -m pytest -v",
        'python -m backend.smoke_cli --repo . --db (Join-Path $env:TEMP "nexus_smoke.db")',
        'python -m backend.readiness_snapshot --repo . --out (Join-Path $env:TEMP "nexus_readiness.json")',
        "```",
    ]
    return "\n".join(lines) + "\n"


def generate_readme(repo_root: Path, out_path: Path, snapshot_path: Path | None = None) -> Path:
    if snapshot_path and snapshot_path.exists():
        snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    else:
        temp_snap = repo_root / "artifacts" / "readiness_snapshot.json"
        snapshot = build_readiness_snapshot(repo_root, temp_snap)

    out_path.write_text(render_readme(snapshot), encoding="utf-8")
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate README.md for enterprise-rag-agent-platform from readiness snapshot")
    parser.add_argument("--repo", default=".", help="Repository root")
    parser.add_argument("--snapshot", default=None, help="Optional existing readiness_snapshot.json")
    parser.add_argument("--out", default="README.md", help="Output README path")
    args = parser.parse_args(argv)

    repo_root = Path(args.repo).resolve()
    snap_path = Path(args.snapshot).resolve() if args.snapshot else None
    out_path = generate_readme(repo_root, repo_root / args.out, snap_path)
    print(json.dumps({"ok": True, "readme": str(out_path)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
