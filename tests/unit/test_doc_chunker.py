from ai_engine.rag.doc_chunker import chunk_document_text


def test_doc_chunker_sections_and_citations() -> None:
    md = "# Overview\nFirst paragraph.\n\n## Security\nPII redaction rules.\n"
    chunks = chunk_document_text(md, "docs/spec.md")
    assert len(chunks) == 2
    assert chunks[0].section == "Overview"
    assert chunks[0].citation == "docs/spec.md:1-2"
    assert chunks[1].section == "Security"
    assert chunks[1].citation == "docs/spec.md:4-5"
