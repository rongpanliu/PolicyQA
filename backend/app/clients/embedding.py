from functools import lru_cache

from langchain_openai import OpenAIEmbeddings

from app.core.config import OPENAI_BASE_URL, get_settings
from app.core.exceptions import BusinessError


@lru_cache
def get_embeddings() -> OpenAIEmbeddings:
    settings = get_settings()
    if not settings.openai_api_key:
        raise BusinessError("请在后端配置 OPENAI_API_KEY", 503)
    return OpenAIEmbeddings(
        model=settings.openai_embedding_model,
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
        chunk_size=10,
        check_embedding_ctx_length=False,
    )
