from dataclasses import dataclass

from ai_engine.rag.chunker import CodeChunk


def build_pgvector_ddl(dimensions: int = 384) -> str:
    if dimensions < 1:
        raise ValueError("dimensions must be positive")
    return f"""
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS code_chunks (
    id BIGSERIAL PRIMARY KEY,
    organization_id TEXT NOT NULL,
    repo_name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    symbol_name TEXT NOT NULL,
    kind TEXT NOT NULL,
    start_line INT NOT NULL,
    end_line INT NOT NULL,
    content_hash TEXT NOT NULL,
    text TEXT NOT NULL,
    embedding vector({dimensions}),
    CONSTRAINT uq_code_chunk_org_hash UNIQUE (organization_id, content_hash)
);

CREATE INDEX IF NOT EXISTS ix_code_chunks_repo_symbol
    ON code_chunks (organization_id, repo_name, symbol_name);
""".strip()


@dataclass(frozen=True)
class UpsertRow:
    organization_id: str
    repo_name: str
    file_path: str
    symbol_name: str
    kind: str
    start_line: int
    end_line: int
    content_hash: str
    text: str


def build_chunk_upsert_rows(
    organization_id: str,
    repo_name: str,
    chunks: list[CodeChunk],
) -> list[UpsertRow]:
    return [
        UpsertRow(
            organization_id=organization_id,
            repo_name=repo_name,
            file_path=c.file_path,
            symbol_name=c.symbol_name,
            kind=c.kind,
            start_line=c.start_line,
            end_line=c.end_line,
            content_hash=c.content_hash,
            text=c.text,
        )
        for c in chunks
    ]
