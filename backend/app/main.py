import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .agents.tutor.graph import build_tutor_graph
from .core.config import get_settings
from .database.connection import init_db
from .routes import (
    student_routes, conversation_routes, document_routes,
    chat_routes, quiz_routes, dashboard_routes,
)
from .services.embedding_service import EmbeddingService
from .services.intent_service import IntentService
from .services.llm_service import LLMService
from .services.rag_service import RAGService
from .services.vector_store_service import VectorStoreService


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    state = app.state
    settings = state.settings
    llm = LLMService(settings)
    state.embeddings = EmbeddingService(settings)
    classifier = IntentService(settings, state.embeddings)
    state.store = VectorStoreService(settings)
    try:
        await state.store.initialize()
        rag = RAGService(settings, state.embeddings, state.store, llm)
        state.graph = build_tutor_graph(settings, classifier, rag, llm)
        yield
    finally:
        await state.store.close()


def create_app(runtime=lifespan):
    settings = get_settings()
    api = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION, lifespan=runtime)
    api.state.settings = settings
    api.state.graph_lock = asyncio.Lock()
    api.state.index_lock = asyncio.Lock()

    @api.exception_handler(ValueError)
    async def invalid_request(request: Request, exc: ValueError):
        status = 404 if str(exc).endswith("not found.") else 400
        return JSONResponse(status_code=status, content={"detail": str(exc)})

    @api.get("/health", tags=["System"])
    def health():
        return {"status": "ok", "version": settings.APP_VERSION}

    for module in (student_routes, conversation_routes, document_routes,
                   chat_routes, quiz_routes, dashboard_routes):
        api.include_router(module.router, prefix="/api/v1")
    return api


app = create_app()
