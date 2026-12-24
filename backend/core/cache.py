import hashlib
import json
from typing import Any


class ResponseCache:
    """Content-addressed in-memory cache (swap/extend with Redis in Phase 5)."""

    def __init__(self) -> None:
        self._store: dict[str, str] = {}

    @staticmethod
    def make_key(model: str, prompt_id: str, prompt_version: str, payload: Any) -> str:
        raw = json.dumps(
            {"model": model, "prompt_id": prompt_id, "v": prompt_version, "payload": payload},
            sort_keys=True,
            default=str,
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get(self, key: str) -> dict[str, Any] | None:
        item = self._store.get(key)
        return json.loads(item) if item else None

    def set(self, key: str, value: dict[str, Any]) -> None:
        self._store[key] = json.dumps(value, default=str)
