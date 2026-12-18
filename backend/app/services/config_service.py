from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.setting import SystemSetting
from app.schemas.config import ModelConfigIn, ModelConfigOut

OPENAI_MODEL_KEY = "openai_model"


def get_model_config(db: Session) -> ModelConfigOut:
    settings = get_settings()
    saved = db.get(SystemSetting, OPENAI_MODEL_KEY)
    return ModelConfigOut(
        model=saved.value if saved else settings.openai_model,
        configured=bool(settings.openai_api_key),
        embedding_model=settings.openai_embedding_model,
    )


def update_model_config(db: Session, payload: ModelConfigIn) -> ModelConfigOut:
    db.merge(SystemSetting(key=OPENAI_MODEL_KEY, value=payload.model))
    db.commit()
    return get_model_config(db)
