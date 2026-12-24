import ast
from dataclasses import dataclass
import hashlib
from pathlib import Path


@dataclass(frozen=True)
class CodeChunk:
    file_path: str
    symbol_name: str
    kind: str
    start_line: int
    end_line: int
    content_hash: str
    text: str

    @property
    def citation(self) -> str:
        return f"{self.file_path}:{self.start_line}-{self.end_line}"


def chunk_python_source(source: str, file_path: str) -> list[CodeChunk]:
    tree = ast.parse(source)
    lines = source.splitlines()
    chunks: list[CodeChunk] = []

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            start = node.lineno
            end = node.end_lineno or node.lineno
            snippet = "\n".join(lines[start - 1 : end])
            digest = hashlib.sha256(snippet.encode("utf-8")).hexdigest()[:16]
            kind = "class" if isinstance(node, ast.ClassDef) else "function"
            chunks.append(
                CodeChunk(
                    file_path=file_path,
                    symbol_name=node.name,
                    kind=kind,
                    start_line=start,
                    end_line=end,
                    content_hash=digest,
                    text=snippet,
                )
            )
    return chunks


def chunk_python_file(path: Path, repo_root: Path) -> list[CodeChunk]:
    rel = path.resolve().relative_to(repo_root.resolve()).as_posix()
    source = path.read_text(encoding="utf-8-sig")
    return chunk_python_source(source, rel)
