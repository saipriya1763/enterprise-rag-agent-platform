from dataclasses import dataclass
import json
import re
import time
from typing import Any

from backend.core.cache import ResponseCache
from backend.core.config import settings
from backend.core.prompt_registry import PromptSpec
from backend.core.tracing import traced


@dataclass
class LLMResponse:
    content: str
    model: str
    prompt_id: str
    prompt_version: str
    cached: bool = False
    provider: str = "offline_fallback"


class LLMClient:
    def __init__(self, cache: ResponseCache | None = None) -> None:
        self.cache = cache or ResponseCache()

    @staticmethod
    def repair_json(raw: str) -> dict[str, Any]:
        match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if not match:
            raise ValueError("No JSON object found in model output")
        return json.loads(match.group(0))

    @traced("llm.complete")
    def complete(
        self,
        prompt: PromptSpec,
        variables: dict[str, Any],
        model: str | None = None,
        trace_id: str | None = None,
    ) -> LLMResponse:
        chosen_model = model or settings.default_model
        rendered_user = prompt.user_template.format(**variables)
        key = self.cache.make_key(chosen_model, prompt.prompt_id, prompt.version, rendered_user)

        cached = self.cache.get(key)
        if cached:
            return LLMResponse(
                content=cached["content"],
                model=chosen_model,
                prompt_id=prompt.prompt_id,
                prompt_version=prompt.version,
                cached=True,
                provider=cached["provider"],
            )

        # Deterministic offline fallback until live Groq/Gemini provider wiring is enabled
        for attempt in range(settings.max_retries):
            try:
                content = (
                    f"[OFFLINE-FALLBACK:{prompt.prompt_id}@{prompt.version}] "
                    f"Context received ({len(rendered_user)} chars)."
                )
                break
            except Exception:
                if attempt == settings.max_retries - 1:
                    raise
                time.sleep(0.2 * (2**attempt))

        self.cache.set(key, {"content": content, "provider": "offline_fallback"})
        return LLMResponse(
            content=content,
            model=chosen_model,
            prompt_id=prompt.prompt_id,
            prompt_version=prompt.version,
            cached=False,
            provider="offline_fallback",
        )
