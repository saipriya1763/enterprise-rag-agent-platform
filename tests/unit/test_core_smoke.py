from pathlib import Path
from backend.core.llm_client import LLMClient
from backend.core.prompt_registry import PromptRegistry
from backend.core.tracing import traces


def test_core_prompt_cache_and_trace() -> None:
    prompts_dir = Path(__file__).resolve().parents[2] / "ai_engine" / "prompts"
    registry = PromptRegistry(prompts_dir)
    spec = registry.load("rag_answer", "v1")

    client = LLMClient()
    first = client.complete(spec, {"question": "Where is auth?", "context": "auth.py:10"})
    second = client.complete(spec, {"question": "Where is auth?", "context": "auth.py:10"})

    assert first.cached is False
    assert second.cached is True
    assert len(traces.spans) >= 2
