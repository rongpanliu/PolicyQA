from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.config import ModelConfigIn, ModelConfigOut
from app.services import config_service

router = APIRouter(prefix="/config", tags=["模型配置"])


@router.get("/model", response_model=ModelConfigOut)
def get_model_config(db: Session = Depends(get_session)):
    return config_service.get_model_config(db)


@router.put("/model", response_model=ModelConfigOut)
def update_model_config(payload: ModelConfigIn, db: Session = Depends(get_session)):
    return config_service.update_model_config(db, payload)
