from pydantic import BaseModel, Field


class DocumentPage(BaseModel):

    document_id: str

    file_name: str

    page_number: int = Field(gt=0)

    text: str = Field(min_length=1)


class ExtractedDocument(BaseModel):

    document_id: str

    file_name: str

    total_pages: int = Field(gt=0)

    extracted_pages: int = Field(gt=0)

    total_characters: int = Field(gt=0)

    pages: list[DocumentPage]



class DocumentChunk(BaseModel):

    chunk_id: str

    document_id: str

    file_name: str

    page_number: int = Field(gt=0)

    chunk_index: int = Field(ge=0)

    text: str = Field(min_length=1)

    character_count: int = Field(gt=0)

class DocumentResponse(BaseModel, from_attributes=True):
    id: int
    student_id: int
    file_name: str
    total_pages: int
    total_chunks: int
