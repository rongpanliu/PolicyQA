from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.logging import logger


class BusinessError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


async def business_error(request: Request, exc: BusinessError):
    return JSONResponse({"detail": str(exc)}, status_code=exc.status)


async def server_error(request: Request, exc: Exception):
    logger.error("请求处理失败 %s %s", request.url.path, type(exc).__name__)
    return JSONResponse({"detail": "服务处理失败"}, status_code=500)
