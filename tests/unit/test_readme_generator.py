import re
from pathlib import Path

from backend.readme_generator import generate_readme


def test_readme_generator_writes_metrics(tmp_path: Path) -> None:
    repo = Path(__file__).resolve().parents[2]
    out = tmp_path / "README.md"
    generate_readme(repo, out)
    text = out.read_text(encoding="utf-8")
    assert "# Enterprise RAG & Agent Platform" in text