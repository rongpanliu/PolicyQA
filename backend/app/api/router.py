from fastapi import APIRouter

from app.api import chat, config, conversations, documents, evaluation

router = APIRouter()
router.include_router(documents.router)
router.include_router(chat.router)
router.include_router(conversations.router)
router.include_router(config.router)
router.include_router(evaluation.router)
