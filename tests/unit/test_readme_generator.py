from pathlib import Path

from backend.readme_generator import generate_readme


def test_readme_generator_writes_metrics(tmp_path: Path) -> None:
    repo = Path(r"C:\Users\SAI PRIYA\nexus-ai")
    out = tmp_path / "README.md"
    generate_readme(repo, out)
    text = out.read_text(encoding="utf-8")
    assert "# Enterprise RAG & Agent Platform" in text
    assert "/rag/hybrid-query" in text
    assert "32" in text or "33" in text
