from dataclasses import dataclass
import hashlib
from pathlib import Path


@dataclass(frozen=True)
class DocChunk:
    file_path: str
    section: str
    start_line: int
    end_line: int
    content_hash: str
    text: str

    @property
    def citation(self) -> str:
        return f"{self.file_path}:{self.start_line}-{self.end_line}"


def chunk_document_text(text: str, file_path: str, max_chars: int = 800) -> list[DocChunk]:
    lines = text.splitlines()
    chunks: list[DocChunk] = []
    current_section = "body"
    buf: list[str] = []
    buf_start: int | None = None

    def flush(end_line: int) -> None:
        nonlocal buf, buf_start
        if not buf or buf_start is None:
            return
        joined = "\n".join(buf).strip()
        if not joined:
            buf = []
            buf_start = None
            return
        digest = hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16]
        chunks.append(
            DocChunk(
                file_path=file_path,
                section=current_section,
                start_line=buf_start,
                end_line=end_line,
                content_hash=digest,
                text=joined,
            )
        )
        buf = []
        buf_start = None

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("#"):
            flush(idx - 1)
            current_section = stripped.lstrip("#").strip() or "section"
            buf_start = idx
            buf.append(line)
            continue

        if not stripped:
            flush(idx - 1)
            continue

        if buf_start is None:
            buf_start = idx
        buf.append(line)
        if sum(len(x) + 1 for x in buf) >= max_chars:
            flush(idx)

    flush(len(lines))
    return chunks


def chunk_document_file(path: Path, repo_root: Path, max_chars: int = 800) -> list[DocChunk]:
    rel = path.resolve().relative_to(repo_root.resolve()).as_posix()
    content = path.read_text(encoding="utf-8-sig")
    return chunk_document_text(content, rel, max_chars=max_chars)
