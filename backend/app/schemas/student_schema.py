from datetime import datetime

from pydantic import Field

from .common_schema import ORMResponse, RequestModel


class StudentCreate(RequestModel):
    name: str = Field(min_length=1, max_length=100)


class StudentUpdate(StudentCreate):
    pass


class StudentResponse(ORMResponse):
    id: int
    name: str
    created_at: datetime
