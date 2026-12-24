from pathlib import Path

from ai_engine.agents.debate import run_multi_agent_debate
from ai_engine.agents.tool_registry import ToolRegistry, ToolSpec, route_model_by_complexity
from ai_engine.evaluation.reflection import run_self_reflection
from ai_engine.memory.conversation_memory import ConversationMemory


def test_memory_debate_tools_and_reflection(tmp_path: Path) -> None:
    mem = ConversationMemory(db_path=tmp_path / "mem.db", buffer_size=4)
    mem.add("s1", "user", "Check pgvector schema citations")
    mem.add("s1", "assistant", "Found schema in database/seeds/pgvector_schema.py")
    assert len(mem.get_recent("s1")) == 2
    assert len(mem.recall("s1", "pgvector schema", top_k=1)) == 1

    debate = run_multi_agent_debate("Should we answer?", ["pgvector stores 1536-d embeddings"])
    assert debate.confidence > 0.7
    assert "proposer_conservative" in [p.agent for p in debate.positions]

    registry = ToolRegistry()
    registry.register(ToolSpec("echo", "Echo payload", "tools:read", lambda p: p))
    assert registry.execute("echo", {"x": 1}, {"tools:read"})["ok"] is True
    assert registry.execute("echo", {"x": 1}, set())["ok"] is False

    route = route_model_by_complexity("Short health check query")
    assert route["tier"] == "low"

    ref = run_self_reflection("Initial answer", ["citation"], max_iterations=2)
    assert ref.passed is True
    assert ref.iterations == 2
