from app.clients.llm_factory import invoke_text
from app.core.config import get_settings
from app.core.logging import logger
from app.prompts.rewrite import REWRITE_PROMPT
from app.schemas.config import ModelConfigOut


def rewrite_query(question: str, model: ModelConfigOut) -> str:
    if not get_settings().enable_query_rewrite:
        return question
    try:
        query, _ = invoke_text(model, REWRITE_PROMPT.format(question=question))
        return query or question
    except Exception as exc:
        logger.warning("问题改写失败，使用原问题 %s", type(exc).__name__)
        return question
