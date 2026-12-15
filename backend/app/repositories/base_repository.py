from typing import Generic, TypeVar

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from backend.app.database.base import Base


ModelType = TypeVar(
    "ModelType",
    bound=Base
)


class BaseRepository(Generic[ModelType]):

    def __init__(
        self,
        db: Session,
        model: type[ModelType]
    ):

        self.db = db
        self.model = model

    # ==========================================
    # Create
    # ==========================================

    def create(
        self,
        entity: ModelType
    ) -> ModelType:

        self.db.add(entity)

        self.db.flush()

        return entity

    # ==========================================
    # Get By ID
    # ==========================================

    def get_by_id(
        self,
        entity_id: int
    ) -> ModelType | None:

        return self.db.get(
            self.model,
            entity_id
        )

    # ==========================================
    # Get All
    # ==========================================

    def get_all(
        self,
        skip: int = 0,
        limit: int = 100
    ) -> list[ModelType]:

        if skip < 0 or limit <= 0:
            raise ValueError("Invalid pagination values.")

        statement = (
            select(self.model)
            .order_by(self.model.id)
            .offset(skip)
            .limit(limit)
        )

        return list(
            self.db.scalars(statement).all()
        )

    # ==========================================
    # Update
    # ==========================================

    def update(
        self,
        entity: ModelType,
        **fields
    ) -> ModelType:

        allowed_fields = {
            column.key
            for column in self.model.__table__.columns
            if not column.primary_key
            and not column.foreign_keys
            and column.key not in {
                "created_at",
                "thread_id",
                "file_hash"
            }
        }

        invalid_fields = set(fields) - allowed_fields

        if invalid_fields:

            raise ValueError(
                f"Invalid update fields: {invalid_fields}"
            )

        for key, value in fields.items():

            setattr(entity, key, value)

        self.db.flush()

        return entity

    # ==========================================
    # Delete
    # ==========================================

    def delete(
        self,
        entity: ModelType
    ) -> None:

        self.db.delete(entity)

        self.db.flush()

    # ==========================================
    # Count
    # ==========================================

    def count(self) -> int:

        statement = (
            select(func.count())
            .select_from(self.model)
        )

        return self.db.scalar(statement) or 0