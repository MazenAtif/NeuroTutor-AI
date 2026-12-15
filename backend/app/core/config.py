from functools import lru_cache
from pathlib import Path
from typing import ClassVar, Literal, Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # ==========================================
    # Environment Configuration
    # ==========================================

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="forbid"
    )

    # ==========================================
    # Application
    # ==========================================

    APP_NAME: str = "NeuroTutor AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    API_PREFIX: str = "/api/v1"

    # ==========================================
    # Project Paths
    # ==========================================

    BASE_DIR: ClassVar[Path] = (
        Path(__file__).resolve().parents[3]
    )

    @property
    def ML_DIR(self) -> Path:
        return self.BASE_DIR / "ml"

    @property
    def ARTIFACTS_DIR(self) -> Path:
        return self.ML_DIR / "artifacts"

    @property
    def STORAGE_DIR(self) -> Path:
        return self.BASE_DIR / "storage"

    @property
    def DOCUMENTS_DIR(self) -> Path:
        return self.STORAGE_DIR / "documents"

    @property
    def INDEXES_DIR(self) -> Path:
        return self.STORAGE_DIR / "indexes"

    # ==========================================
    # Ollama
    # ==========================================

    OLLAMA_BASE_URL: str = "http://localhost:11434"

    OLLAMA_TIMEOUT: int = Field(
        default=180,
        gt=0
    )

    OLLAMA_KEEP_ALIVE: str = "30m"
    # ==========================================
    # LLM
    # ==========================================

    LLM_MODEL: str = "qwen2.5:3b"

    TEMPERATURE: float = Field(
        default=0.3,
        ge=0,
        le=2
    )

    # ==========================================
    # Embeddings
    # ==========================================

    INTENT_EMBEDDING_MODEL: str = "all-minilm:22m"
    RAG_EMBEDDING_MODEL: str = "all-minilm:22m"
    EMBEDDING_BATCH_SIZE: int = Field(
        default=32,
        gt=0
    )

    # ==========================================
    # Intent Classification
    # ==========================================

    INTENT_MODEL_FILE: str = "intent_ensemble_v2.joblib"

    CONFIDENCE_THRESHOLD: float = Field(
        default=0.65,
        ge=0,
        le=1
    )

    @property
    def INTENT_MODEL_PATH(self) -> Path:
        return self.ARTIFACTS_DIR / self.INTENT_MODEL_FILE

    # ==========================================
    # RAG Settings
    # ==========================================

    CHUNK_SIZE: int = Field(
        default=800,
        gt=0
    )

    CHUNK_OVERLAP: int = Field(
        default=120,
        ge=0
    )

    TOP_K: int = Field(
        default=5,
        gt=0
    )

    # ==========================================
    # Quiz Settings
    # ==========================================

    DEFAULT_QUIZ_SIZE: int = Field(
        default=5,
        gt=0,
        le=30
    )

    DEFAULT_DIFFICULTY: Literal[
        "easy",
        "medium",
        "hard"
    ] = "medium"

    # ==========================================
    # Database
    # ==========================================

    DATABASE_NAME: str = "neurotutor.db"

    @property
    def DATABASE_PATH(self) -> Path:
        return self.STORAGE_DIR / self.DATABASE_NAME

    @property
    def DATABASE_URL(self) -> str:
        return f"sqlite:///{self.DATABASE_PATH.as_posix()}"

    # ==========================================
    # Qdrant Vector Database
    # ==========================================

    QDRANT_COLLECTION_NAME: str = "neurotutor_lectures"

    QDRANT_VECTOR_SIZE: int = Field(
        default=384,
        gt=0    
    )

    @property
    def QDRANT_PATH(self) -> Path:
        return self.INDEXES_DIR / "qdrant"
    
    # ==========================================
    # Validation
    # ==========================================

    @model_validator(mode="after")
    def validate_chunk_settings(self) -> Self:

        if self.CHUNK_OVERLAP >= self.CHUNK_SIZE:

            raise ValueError(
                "CHUNK_OVERLAP must be smaller than CHUNK_SIZE"
            )

        return self

    # ==========================================
    # Directory Initialization
    # ==========================================

    def initialize_directories(self) -> None:

        directories = [
            self.STORAGE_DIR,
            self.DOCUMENTS_DIR,
            self.INDEXES_DIR,
            self.QDRANT_PATH
        ]

        for directory in directories:

            directory.mkdir(
                parents=True,
                exist_ok=True
            )


@lru_cache(maxsize=1)
def get_settings() -> Settings:

    return Settings()