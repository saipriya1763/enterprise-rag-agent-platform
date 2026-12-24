from dataclasses import dataclass
from pathlib import Path

from ai_engine.rag.chunker import chunk_python_file
from ai_engine.rag.doc_chunker import chunk_document_file
from ai_engine.rag.repo_ingestor import DEFAULT_SKIP_DIRS


@dataclass(frozen=True)
class IndexedItem:
    source_type: str  # code | doc
    file_path: str
    label: str
    start_line: int
    end_line: int
    content_hash: str
    text: str

    @property
    def citation(self) -> str:
        return f"{self.file_path}:{self.start_line}-{self.end_line}"


@dataclass(frozen=True)
class HybridIngestSummary:
    code_files: int
    doc_files: int
    total_raw: int
    unique_items: int
    items: list[IndexedItem]


def ingest_hybrid_workspace(
    repo_root: Path,
    doc_extensions: set[str] | None = None,
    skip_dirs: set[str] | None = None,
) -> HybridIngestSummary:
    ignored = skip_dirs or DEFAULT_SKIP_DIRS
    doc_exts = doc_extensions or {".md", ".txt"}

    code_files = 0
    doc_files = 0
    raw_count = 0
    seen_hashes: set[str] = set()
    items: list[IndexedItem] = []

    for path in sorted(repo_root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in ignored for part in path.parts):
            continue

        suffix = path.suffix.lower()
        if suffix == ".py":
            code_files += 1
            for ch in chunk_python_file(path, repo_root):
                raw_count += 1
                if ch.content_hash in seen_hashes:
                    continue
                seen_hashes.add(ch.content_hash)
                items.append(
                    IndexedItem(
                        source_type="code",
                        file_path=ch.file_path,
                        label=ch.symbol_name,
                        start_line=ch.start_line,
                        end_line=ch.end_line,
                        content_hash=ch.content_hash,
                        text=ch.text,
                    )
                )
        elif suffix in doc_exts:
            doc_files += 1
            for dc in chunk_document_file(path, repo_root):
                raw_count += 1
                if dc.content_hash in seen_hashes:
                    continue
                seen_hashes.add(dc.content_hash)
                items.append(
                    IndexedItem(
                        source_type="doc",
                        file_path=dc.file_path,
                        label=dc.section,
                        start_line=dc.start_line,
                        end_line=dc.end_line,
                        content_hash=dc.content_hash,
                        text=dc.text,
                    )
                )

    return HybridIngestSummary(
        code_files=code_files,
        doc_files=doc_files,
        total_raw=raw_count,
        unique_items=len(items),
        items=items,
    )
