from fastapi import APIRouter

from app.api.v1.analysis import router as analysis_router
from app.api.v1.documents import router as documents_router
from app.api.v1.knowledge import router as knowledge_router

api_router = APIRouter()
api_router.include_router(knowledge_router)
api_router.include_router(documents_router)
api_router.include_router(analysis_router)

@api_router.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}