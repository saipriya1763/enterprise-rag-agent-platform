import argparse
import ast
import json
from pathlib import Path

from ai_engine.rag.hybrid_ingestor import ingest_hybrid_workspace
from backend import main as backend_main


def collect_routes() -> list[dict[str, str]]:
    routes: list[dict[str, str]] = []
    for route in backend_main.app.routes:
        methods = sorted(m for m in getattr(route, "methods", set()) if m not in {"HEAD", "OPTIONS"})
        if methods:
            routes.append({"path": route.path, "methods": ",".join(methods)})
    routes.sort(key=lambda r: (r["path"], r["methods"]))
    return routes


def count_test_functions(tests_dir: Path) -> int:
    total = 0
    for path in sorted(tests_dir.rglob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        total += sum(
            1
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
        )
    return total


def build_readiness_snapshot(repo_root: Path, out_path: Path) -> dict[str, object]:
    ingested = ingest_hybrid_workspace(repo_root)
    snapshot: dict[str, object] = {
        "project": "enterprise-rag-agent-platform",
        "app_title": backend_main.app.title,
        "version": backend_main.app.version,
        "test_functions": count_test_functions(repo_root / "tests"),
        "endpoints": collect_routes(),
        "workspace_index": {
            "code_files": ingested.code_files,
            "doc_files": ingested.doc_files,
            "total_raw_chunks": ingested.total_raw,
            "unique_chunks": ingested.unique_items,
        },
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    return snapshot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate readiness snapshot for enterprise-rag-agent-platform")
    parser.add_argument("--repo", default=".", help="Repository root")
    parser.add_argument("--out", default="artifacts/readiness_snapshot.json", help="Output JSON path")
    args = parser.parse_args(argv)

    snap = build_readiness_snapshot(Path(args.repo).resolve(), Path(args.out).resolve())
    print(json.dumps({"ok": True, "out": args.out, "test_functions": snap["test_functions"], "endpoints": len(snap["endpoints"])}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
