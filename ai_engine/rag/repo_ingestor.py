from dataclasses import dataclass
from pathlib import Path

from ai_engine.rag.chunker import CodeChunk, chunk_python_file

DEFAULT_SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    "node_modules",
    ".next",
    "dist",
}


@dataclass(frozen=True)
class RepoIngestSummary:
    files_scanned: int
    chunks_total: int
    chunks_deduped: int
    chunks: list[CodeChunk]


def ingest_python_repo(repo_root: Path, skip_dirs: set[str] | None = None) -> RepoIngestSummary:
    ignored = skip_dirs or DEFAULT_SKIP_DIRS
    files_scanned = 0
    seen_hashes: set[str] = set()
    unique_chunks: list[CodeChunk] = []
    raw_count = 0

    for path in sorted(repo_root.rglob("*.py")):
        if any(part in ignored for part in path.parts):
            continue
        files_scanned += 1
        for chunk in chunk_python_file(path, repo_root):
            raw_count += 1
            if chunk.content_hash in seen_hashes:
                continue
            seen_hashes.add(chunk.content_hash)
            unique_chunks.append(chunk)

    return RepoIngestSummary(
        files_scanned=files_scanned,
        chunks_total=raw_count,
        chunks_deduped=len(unique_chunks),
        chunks=unique_chunks,
    )
