import argparse
import json
from pathlib import Path

from ai_engine.rag.answerer import answer_code_question
from ai_engine.rag.repo_ingestor import ingest_python_repo


def run_cli(repo_path: Path, question: str, top_k: int = 3) -> dict[str, object]:
    summary = ingest_python_repo(repo_path)
    result = answer_code_question(question, summary.chunks, top_k=top_k)
    return {
        "repo": str(repo_path),
        "files_scanned": summary.files_scanned,
        "unique_chunks": summary.chunks_deduped,
        "refused": result.refused,
        "confidence": result.confidence,
        "citations": result.citations,
        "answer": result.answer,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="NEXUS AI local repo RAG query CLI")
    parser.add_argument("--repo", required=True, help="Path to local Python repository")
    parser.add_argument("--question", required=True, help="Code lookup question")
    parser.add_argument("--top-k", type=int, default=3, help="Number of chunks to cite")
    args = parser.parse_args(argv)

    payload = run_cli(Path(args.repo), args.question, top_k=args.top_k)
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
