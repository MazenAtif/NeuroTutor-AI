from pydantic import BaseModel, Field


class SearchResult(BaseModel):

    chunk_id: str

    document_id: str

    file_name: str

    page_number: int = Field(gt=0)

    chunk_index: int = Field(ge=0)

    text: str

    score: float


class RAGSource(BaseModel):

    file_name: str

    page_number: int = Field(gt=0)

    score: float

    chunk_id: str


class RAGResponse(BaseModel):

    question: str

    answer: str

    sources: list[RAGSource]

    retrieved_chunks: int = Field(ge=0)

    response_time: float = Field(ge=0)