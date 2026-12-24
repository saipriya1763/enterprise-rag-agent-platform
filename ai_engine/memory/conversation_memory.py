import sqlite3
from dataclasses import dataclass
from pathlib import Path


@dataclass
class MemoryItem:
    role: str
    content: str
    score: float = 0.0


class ConversationMemory:
    def __init__(self, db_path: str | Path = "nexus_memory.db", buffer_size: int = 6) -> None:
        self.db_path = str(db_path)
        self.buffer_size = buffer_size
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    def add(self, session_id: str, role: str, content: str) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO memory_messages (session_id, role, content) VALUES (?, ?, ?)",
                (session_id, role, content),
            )
            conn.commit()

    def get_recent(self, session_id: str) -> list[MemoryItem]:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT role, content FROM memory_messages WHERE session_id = ? ORDER BY id DESC LIMIT ?",
                (session_id, self.buffer_size),
            ).fetchall()
        return [MemoryItem(role=r, content=c, score=1.0) for r, c in reversed(rows)]

    def recall(self, session_id: str, query: str, top_k: int = 3) -> list[MemoryItem]:
        terms = {t.lower() for t in query.split() if len(t) > 2}
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT role, content FROM memory_messages WHERE session_id = ? ORDER BY id DESC",
                (session_id,),
            ).fetchall()
        scored: list[MemoryItem] = []
        for role, content in rows:
            words = {w.lower().strip(".,!?") for w in content.split()}
            overlap = len(terms & words)
            if overlap > 0:
                scored.append(MemoryItem(role=role, content=content, score=overlap / max(len(terms), 1)))
        scored.sort(key=lambda x: x.score, reverse=True)
        return scored[:top_k]
