from langchain_openai import ChatOpenAI

from app.core.config import OPENAI_BASE_URL, get_settings
from app.core.exceptions import BusinessError
from app.schemas.config import ModelConfigOut


def create_chat_model(config: ModelConfigOut) -> ChatOpenAI:
    settings = get_settings()
    if not settings.openai_api_key:
        raise BusinessError("请在后端配置 OPENAI_API_KEY", 503)
    return ChatOpenAI(
        model=config.model,
        base_url=settings.openai_base_url,
        api_key=settings.openai_api_key,
        temperature=None,
    )


def invoke_text(config: ModelConfigOut, prompt: str) -> tuple[str, dict]:
    message = create_chat_model(config).invoke(prompt)
    content = message.content
    if isinstance(content, list):
        content = "".join(
            part if isinstance(part, str) else part.get("text", "") for part in content
        )
    return content.strip(), dict(message.usage_metadata or {})
