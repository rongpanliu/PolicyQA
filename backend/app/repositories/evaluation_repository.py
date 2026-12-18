from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessError
from app.models.evaluation import EvaluationCase, EvaluationDataset, EvaluationResult, EvaluationRun


def list_datasets(db: Session):
    query = (
        select(
            EvaluationDataset.id, EvaluationDataset.name, EvaluationDataset.description,
            EvaluationDataset.created_at, func.count(EvaluationCase.id).label("case_count"),
        )
        .outerjoin(EvaluationCase, EvaluationCase.dataset_id == EvaluationDataset.id)
        .group_by(EvaluationDataset.id, EvaluationDataset.name,
                  EvaluationDataset.description, EvaluationDataset.created_at)
        .order_by(EvaluationDataset.created_at.desc())
    )
    return db.execute(query).mappings().all()


def list_cases(db: Session, dataset_id: str):
    return db.scalars(
        select(EvaluationCase).where(EvaluationCase.dataset_id == dataset_id)
        .order_by(EvaluationCase.created_at)
    ).all()


def list_runs(db: Session):
    return db.scalars(select(EvaluationRun).order_by(EvaluationRun.created_at.desc())).all()


def get_run(db: Session, run_id: str) -> EvaluationRun:
    run = db.get(EvaluationRun, run_id)
    if not run:
        raise BusinessError("评估任务不存在", 404)
    return run


def list_results(db: Session, run_id: str):
    query = (
        select(EvaluationResult, EvaluationCase)
        .join(EvaluationCase, EvaluationResult.case_id == EvaluationCase.id)
        .where(EvaluationResult.run_id == run_id)
        .order_by(EvaluationResult.created_at)
    )
    return db.execute(query).all()
