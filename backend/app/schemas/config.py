from pydantic import BaseModel, ConfigDict, Field


class ModelConfigIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    model: str = Field(min_length=1)


class ModelConfigOut(BaseModel):
    model: str
    configured: bool
    embedding_model: str
