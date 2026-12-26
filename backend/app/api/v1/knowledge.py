"""HTTP router for managing the Article 54(1) KUHP knowledge base."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.deps import AdminUser, DbSession
from app.repositories.knowledge_repo import KnowledgeRepository
from app.schemas.knowledge import (
    AturanCreate,
    AturanRead,
    AturanUpdate,
    IndikatorCreate,
    IndikatorRead,
    IndikatorUpdate,
    KeadaanCreate,
    KeadaanRead,
    KeadaanUpdate,
)
from app.services.knowledge_service import KnowledgeService

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


def get_knowledge_service(db: DbSession) -> KnowledgeService:
    """Build a request-scoped ``KnowledgeService`` backed by the current DB session."""
    return KnowledgeService(KnowledgeRepository(db))


KnowledgeSvc = Annotated[KnowledgeService, Depends(get_knowledge_service)]


# --- Keadaan (GET is public for the Dasar Hukum page; writes require Admin) ---


@router.get("/keadaan", response_model=list[KeadaanRead])
def list_keadaan(service: KnowledgeSvc) -> list[KeadaanRead]:
    """Return all Article 54(1) KUHP considerations ordered by code."""
    return [KeadaanRead.model_validate(item) for item in service.list_keadaan()]


@router.get("/keadaan/{id_keadaan}", response_model=KeadaanRead)
def get_keadaan(id_keadaan: int, service: KnowledgeSvc) -> KeadaanRead:
    """Return a single consideration by its primary key."""
    return KeadaanRead.model_validate(service.get_keadaan(id_keadaan))


@router.post("/keadaan", response_model=KeadaanRead, status_code=status.HTTP_201_CREATED)
def create_keadaan(
    payload: KeadaanCreate,
    service: KnowledgeSvc,
    _admin: AdminUser,
) -> KeadaanRead:
    """Create a new consideration (Admin only)."""
    return KeadaanRead.model_validate(service.create_keadaan(payload))


@router.patch("/keadaan/{id_keadaan}", response_model=KeadaanRead)
def update_keadaan(
    id_keadaan: int,
    payload: KeadaanUpdate,
    service: KnowledgeSvc,
    _admin: AdminUser,
) -> KeadaanRead:
    """Partially update an existing consideration (Admin only)."""
    return KeadaanRead.model_validate(service.update_keadaan(id_keadaan, payload))


@router.delete("/keadaan/{id_keadaan}", status_code=status.HTTP_204_NO_CONTENT)
def delete_keadaan(
    id_keadaan: int,
    service: KnowledgeSvc,
    _admin: AdminUser,
) -> Response:
    """Delete an existing consideration (Admin only)."""
    service.delete_keadaan(id_keadaan)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Indikator ---


@router.get("/indikator", response_model=list[IndikatorRead])
def list_indikator(service: KnowledgeSvc) -> list[IndikatorRead]:
    """Return all indicators ordered by code."""
    return [IndikatorRead.model_validate(item) for item in service.list_indikator()]


@router.get("/indikator/{id_indikator}", response_model=IndikatorRead)
def get_indikator(id_indikator: int, service: KnowledgeSvc) -> IndikatorRead:
    """Return a single indicator by its primary key."""
    return IndikatorRead.model_validate(service.get_indikator(id_indikator))


@router.post("/indikator", response_model=IndikatorRead, status_code=status.HTTP_201_CREATED)
def create_indikator(
    payload: IndikatorCreate,
    service: KnowledgeSvc,
    _admin: AdminUser,
) -> IndikatorRead:
    """Create a new indicator linked to a consideration (Admin only)."""
    return IndikatorRead.model_validate(service.create_indikator(payload))


@router.patch("/indikator/{id_indikator}", response_model=IndikatorRead)
def update_indikator(
    id_indikator: int,
    payload: IndikatorUpdate,
    service: KnowledgeSvc,
    _admin: AdminUser,
) -> IndikatorRead:
    """Partially update an existing indicator (Admin only)."""
    return IndikatorRead.model_validate(service.update_indikator(id_indikator, payload))


@router.delete("/indikator/{id_indikator}", status_code=status.HTTP_204_NO_CONTENT)
def delete_indikator(
    id_indikator: int,
    service: KnowledgeSvc,
    _admin: AdminUser,
) -> Response:
    """Delete an existing indicator (Admin only)."""
    service.delete_indikator(id_indikator)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Aturan ---


@router.get("/aturan", response_model=list[AturanRead])
def list_aturan(service: KnowledgeSvc) -> list[AturanRead]:
    """Return all IF-THEN expert rules ordered by code."""
    return [AturanRead.model_validate(item) for item in service.list_aturan()]


@router.get("/aturan/{id_aturan}", response_model=AturanRead)
def get_aturan(id_aturan: int, service: KnowledgeSvc) -> AturanRead:
    """Return a single IF-THEN rule by its primary key."""
    return AturanRead.model_validate(service.get_aturan(id_aturan))


@router.post("/aturan", response_model=AturanRead, status_code=status.HTTP_201_CREATED)
def create_aturan(
    payload: AturanCreate,
    service: KnowledgeSvc,
    _admin: AdminUser,
) -> AturanRead:
    """Create a new IF-THEN rule (Admin only)."""
    return AturanRead.model_validate(service.create_aturan(payload))


@router.patch("/aturan/{id_aturan}", response_model=AturanRead)
def update_aturan(
    id_aturan: int,
    payload: AturanUpdate,
    service: KnowledgeSvc,
    _admin: AdminUser,
) -> AturanRead:
    """Partially update an existing IF-THEN rule (Admin only)."""
    return AturanRead.model_validate(service.update_aturan(id_aturan, payload))


@router.delete("/aturan/{id_aturan}", status_code=status.HTTP_204_NO_CONTENT)
def delete_aturan(
    id_aturan: int,
    service: KnowledgeSvc,
    _admin: AdminUser,
) -> Response:
    """Delete an existing IF-THEN rule (Admin only)."""
    service.delete_aturan(id_aturan)
    return Response(status_code=status.HTTP_204_NO_CONTENT)