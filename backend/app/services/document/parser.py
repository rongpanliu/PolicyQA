import re
import shutil
from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from app.core.config import get_settings
from app.core.exceptions import BusinessError
from app.core.logging import logger

PAGE_MARKER = re.compile(r"^<!-- page: (\d+) -->$", re.MULTILINE)
IMAGE = re.compile(r"!\[([^\]]*)\]\(images/[^)\n]+\)")


def _markdown_dir(document_id: str) -> Path:
    return get_settings().upload_dir / "md" / str(UUID(document_id))


def delete_markdown(document_id: str) -> None:
    directory = _markdown_dir(document_id)
    if directory.exists():
        shutil.rmtree(directory)


def _export_pdf(pdf: Path, directory: Path) -> None:
    from docvortex.export import materialize_middle, validate_materialized_assets
    from mineru import ParseResult, parse

    result = parse(pdf, tier=get_settings().mineru_tier)
    # 与 MinerU 的 save 一样外置图片，逐页渲染以保留问答引用所需的页码。
    middle, assets = materialize_middle(result.middle_json)
    validate_materialized_assets(middle, assets)
    with (directory / "document.md").open("w", encoding="utf-8", newline="\n") as stream:
        for page in middle.pages:
            single = middle.model_copy(update={"pages": [page]})
            text = ParseResult(single).markdown()
            stream.write(f"<!-- page: {page.page_idx + 1} -->\n\n{text}\n\n")
    for name, data in assets.items():
        asset = directory / name
        if not asset.resolve().is_relative_to(directory.resolve()):
            raise ValueError("无效的 MinerU 图片路径")
        asset.parent.mkdir(parents=True, exist_ok=True)
        asset.write_bytes(data)


def convert_pdf(pdf: Path, document_id: str) -> Path:
    if pdf.suffix.lower() != ".pdf":
        raise BusinessError("仅支持 PDF 文档，请转换为 PDF 后重新上传")
    directory = _markdown_dir(document_id)
    markdown = directory / "document.md"
    # 向量化失败后可复用上次完整的转换结果。
    if markdown.is_file():
        return markdown
    try:
        directory.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=directory.parent) as tmp:
            output = Path(tmp) / "result"
            output.mkdir()
            _export_pdf(pdf, output)
            if not any(read_markdown_pages(output / markdown.name)):
                raise BusinessError("MinerU 未提取到正文，请检查 PDF 或切换解析模式后重试")
            output.rename(directory)
    except BusinessError:
        raise
    except ImportError as exc:
        logger.exception("MinerU 依赖加载失败")
        raise BusinessError("无法加载 MinerU，请检查后端 Python 环境和依赖", 503) from exc
    except PermissionError as exc:
        logger.exception("文档 %s 转换时目录访问被拒绝", document_id)
        raise BusinessError("请检查 MinerU 模型缓存和 Markdown 输出目录的读写权限", 503) from exc
    except Exception as exc:
        logger.exception("文档 %s 转换失败", document_id)
        raise BusinessError("MinerU 转换失败，请检查 PDF 文件、解析模型和输出目录") from exc
    return markdown


def read_markdown_pages(markdown: Path) -> Iterator[tuple[int, str]]:
    parts = PAGE_MARKER.split(markdown.read_text(encoding="utf-8-sig"))
    for page, content in zip(parts[1::2], parts[2::2]):
        # 原文件保留图片，检索正文只保留图片说明。
        text = IMAGE.sub(r"\1", content).strip()
        if text:
            yield int(page), text
