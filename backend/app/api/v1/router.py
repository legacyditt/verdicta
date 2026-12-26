from fastapi import APIRouter

from app.api.v1.knowledge import router as knowledge_router

api_router = APIRouter()
api_router.include_router(knowledge_router)


@api_router.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}