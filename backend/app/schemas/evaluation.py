from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class EvaluationCaseIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    question: str = Field(min_length=2, max_length=2000)
    reference_answer: str = ""
    expected_chunk_ids: list[str] = Field(default_factory=list)
    question_type: str = Field(default="direct", max_length=64)
    should_refuse: bool = False
    metadata: dict = Field(default_factory=dict)


class DatasetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    cases: list[EvaluationCaseIn] = Field(min_length=1)


class RunCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    dataset_id: str
    name: str = Field(min_length=1, max_length=200)
    mode: Literal["vector", "hybrid", "hybrid_rerank", "full"] = "full"
    top_k: int = Field(default=8, ge=1, le=50)
    rerank_top_k: int = Field(default=4, ge=1, le=20)
    min_evidence_score: float = Field(default=0.25, ge=0, le=1)
    enable_judge: bool = False


class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    dataset_id: str
    name: str
    status: str
    rag_config: dict
    metrics: dict
    error_message: str | None
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
