from pathlib import Path

from fastapi import UploadFile

from app.core.config import BACKEND_ROOT, get_settings
from app.core.exceptions import BusinessError


def save_upload(upload: UploadFile, document_id: str) -> tuple[str, Path]:
    filename = Path((upload.filename or "").replace("\\", "/")).name
    suffix = Path(filename).suffix.lower()
    if suffix not in {".txt", ".docx", ".pdf"} or len(filename) > 255:
        raise BusinessError("仅支持文件名不超过 255 个字符的 PDF、DOCX 和 TXT 文档")
    settings = get_settings()
    limit = settings.max_upload_mb * 1024 * 1024
    content = upload.file.read(limit + 1)
    if not content:
        raise BusinessError("上传文件为空")
    if len(content) > limit:
        raise BusinessError(f"文件不能超过 {settings.max_upload_mb} MB", 413)
    directory = BACKEND_ROOT / settings.upload_path
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{document_id}{suffix}"
    path.write_bytes(content)
    return filename, path
