from datetime import datetime

from sqlalchemy import JSON, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Record


class EvaluationDataset(Record, Base):
    __tablename__ = "evaluation_datasets"

    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)


class EvaluationCase(Record, Base):
    __tablename__ = "evaluation_cases"

    dataset_id: Mapped[str] = mapped_column(ForeignKey("evaluation_datasets.id"), index=True)
    question: Mapped[str] = mapped_column(Text)
    reference_answer: Mapped[str] = mapped_column(Text)
    expected_chunk_ids: Mapped[list[str]] = mapped_column(JSON)
    question_type: Mapped[str] = mapped_column(String(64))
    should_refuse: Mapped[bool]
    metadata_json: Mapped[dict] = mapped_column(JSON)


class EvaluationRun(Record, Base):
    __tablename__ = "evaluation_runs"

    dataset_id: Mapped[str] = mapped_column(ForeignKey("evaluation_datasets.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(
        Enum("pending", "running", "completed", "failed"), default="pending"
    )
    rag_config: Mapped[dict] = mapped_column(JSON)
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None]
    completed_at: Mapped[datetime | None]


class EvaluationResult(Record, Base):
    __tablename__ = "evaluation_results"

    run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"), index=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("evaluation_cases.id"), index=True)
    answer: Mapped[str] = mapped_column(Text)
    refused: Mapped[bool]
    retrieved_chunk_ids: Mapped[list[str]] = mapped_column(JSON)
    cited_chunk_ids: Mapped[list[str]] = mapped_column(JSON)
    metrics: Mapped[dict] = mapped_column(JSON)
    judge_score: Mapped[dict] = mapped_column(JSON)
    trace: Mapped[dict] = mapped_column(JSON)
    latency_ms: Mapped[int]
    token_usage: Mapped[dict] = mapped_column(JSON)
