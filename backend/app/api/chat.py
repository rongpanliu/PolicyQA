from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.core.database import SessionLocal
from app.core.exceptions import BusinessError
from app.core.logging import logger
from app.repositories.chat_repository import get_conversation
from app.schemas.chat import ChatRequest
from app.services.chat_service import save_chat
from app.services.rag.rag_service import answer_question
from app.utils.sse import event

router = APIRouter(prefix="/chat", tags=["智能问答"])


def generate(payload: ChatRequest):
    yield event("status", {"stage": "retrieving", "message": "正在检索政策依据"})
    try:
        with SessionLocal() as db:
            if payload.conversation_id:
                get_conversation(db, payload.conversation_id)
            result = answer_question(db, payload.question, payload.filters)
        yield event("status", {"stage": "retrieved", "message": "政策检索完成"})
        for start in range(0, len(result.answer), 24):
            yield event("token", {"content": result.answer[start:start + 24]})
        with SessionLocal() as db:
            conversation_id, message_id = save_chat(db, payload, result)
        yield event("done", {
            "conversation_id": conversation_id,
            "message_id": message_id,
            "refused": result.refused,
            "refusal_reason": result.trace.get("refusal_reason"),
            "citations": result.citations,
            "latency_ms": result.latency_ms,
            "trace": result.trace if payload.debug else None,
        })
    except BusinessError as exc:
        yield event("error", {"message": str(exc)})
    except Exception as exc:
        logger.error("问答处理失败 %s", type(exc).__name__)
        yield event("error", {"message": "问答服务处理失败"})


@router.post("/stream", response_class=StreamingResponse)
def chat_stream(payload: ChatRequest):
    return StreamingResponse(generate(payload), media_type="text/event-stream")
