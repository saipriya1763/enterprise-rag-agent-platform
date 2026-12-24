from pydantic import BaseModel, Field


class RagQueryRequest(BaseModel):
    question: str = Field(min_length=1)
    sources: dict[str, str] = Field(default_factory=dict)
    top_k: int = Field(default=3, ge=1, le=20)
    organization_id: str | None = None


class RagQueryResponse(BaseModel):
    answer: str
    citations: list[str]
    refused: bool
    confidence: float
    trace_spans_recorded: int


class EvalCaseInput(BaseModel):
    query: str
    expected_symbols: list[str]


class EvalRunRequest(BaseModel):
    sources: dict[str, str]
    cases: list[EvalCaseInput]
    k: int = Field(default=3, ge=1, le=20)
    organization_id: str | None = None


class EvalRunResponse(BaseModel):
    total: int
    recall_at_k: float
    refusal_rate: float
    chunk_count: int
