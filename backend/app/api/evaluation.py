from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.repositories import evaluation_repository
from app.schemas.evaluation import DatasetCreate, RunCreate, RunOut
from app.services import evaluation_service

router = APIRouter(prefix="/evaluation", tags=["RAG 评估"])


@router.post("/datasets")
def create_dataset(payload: DatasetCreate, db: Session = Depends(get_session)):
    return evaluation_service.create_dataset(db, payload)


@router.get("/datasets")
def list_datasets(db: Session = Depends(get_session)):
    return evaluation_repository.list_datasets(db)


@router.post("/runs", response_model=RunOut)
def start_run(payload: RunCreate, tasks: BackgroundTasks, db: Session = Depends(get_session)):
    run = evaluation_service.create_run(db, payload)
    tasks.add_task(evaluation_service.execute_evaluation_run, run.id)
    return run


@router.get("/runs", response_model=list[RunOut])
def list_runs(db: Session = Depends(get_session)):
    return evaluation_repository.list_runs(db)


@router.get("/runs/{run_id}")
def run_detail(run_id: str, db: Session = Depends(get_session)):
    return evaluation_service.run_detail(db, run_id)
