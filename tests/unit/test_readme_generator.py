import re
from pathlib import Path

from backend.readme_generator import generate_readme


def test_readme_generator_writes_metrics(tmp_path: Path) -> None:
    repo = Path(r"C:\Users\SAI PRIYA\nexus-ai")
    out = tmp_path / "README.md"
    generate_readme(repo, out)
    text = out.read_text(encoding="utf-8")
    assert "# Enterprise RAG & Agent Platform" in text
    assert "/rag/hybrid-query" in text
    match = re.search(r"Pytest suite:\*\* `(\d+)` passing tests", text)
    assert match is not None
    assert int(match.group(1)) >= 34
