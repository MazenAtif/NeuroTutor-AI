from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PositiveInt


class RequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class ORMResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Citation(BaseModel):
    file_name: str
    page_number: PositiveInt | Annotated[str, Field(pattern=r"^[1-9]\d*-[1-9]\d*$")]
    score: float | None = None
    chunk_id: str | None = None
