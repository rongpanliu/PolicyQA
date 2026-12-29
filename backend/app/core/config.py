from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
OPENAI_BASE_URL = "https://api.openai-proxy.org/v1"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "政务政策 RAG 系统"
    api_prefix: str = "/api"
    cors_origins: str = "http://localhost:5173"
    database_url: SecretStr = SecretStr(
        "mysql+pymysql://root@127.0.0.1:3306/gov_rag?charset=utf8mb4"
    )
    upload_path: Path = Path("data/upload")
    mineru_tier: Literal["flash", "basic", "standard", "advanced"] = "flash"
    max_upload_mb: int = Field(20, gt=0)
    milvus_uri: str = ""
    milvus_path: Path = Path("data/milvus")

    openai_api_key: SecretStr = SecretStr("")
    openai_base_url:str = "https://api.openai-proxy.org/v1"
    openai_model: str = Field("gpt-4.1-mini", min_length=1)
    openai_embedding_model: Literal["text-embedding-3-small", "text-embedding-3-large"] = (
        "text-embedding-3-small"
    )

    enable_query_rewrite: bool = True
    enable_reranker: bool = True
    reranker_model: str = "BAAI/bge-reranker-base"
    rerank_top_k: int = Field(4, ge=1, le=20)
    min_evidence_score: float = Field(0.25, ge=0, le=1)

    @property
    def upload_dir(self) -> Path:
        return BACKEND_ROOT / self.upload_path


@lru_cache
def get_settings() -> Settings:
    return Settings()
