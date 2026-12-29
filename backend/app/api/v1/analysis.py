"""HTTP router for Forward Chaining analysis runs and period recaps."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.deps import AdminUser, CurrentUser, DbSession
from app.repositories.analysis_repo import AnalysisRepository
from app.repositories.document_repo import DocumentRepository
from app.repositories.knowledge_repo import KnowledgeRepository
from app.schemas.analysis import (
    HasilAnalisisDetailRead,
    HasilAnalisisRead,
    PeriodRecapRead,
)
from app.services.analysis_service import AnalysisService

router = APIRouter(prefix="/analysis", tags=["analysis"])


def get_analysis_service(db: DbSession) -> AnalysisService:
    """Build a request-scoped ``AnalysisService`` backed by the current DB session."""
    return AnalysisService(
        analysis_repo=AnalysisRepository(db),
        doc_repo=DocumentRepository(db),
        knowledge_repo=KnowledgeRepository(db),
    )


AnalysisSvc = Annotated[AnalysisService, Depends(get_analysis_service)]


@router.get("/recap/periods", response_model=PeriodRecapRead)
def get_period_recap(
    service: AnalysisSvc,
    _admin: AdminUser,
) -> PeriodRecapRead:
    """Return frequency and percentage recap across KUHP periods (Admin only)."""
    return service.get_period_recap()


@router.post(
    "/documents/{id_dokumen}",
    response_model=HasilAnalisisDetailRead,
    status_code=status.HTTP_201_CREATED,
)
def run_document_analysis(
    id_dokumen: int,
    service: AnalysisSvc,
    user: CurrentUser,
) -> HasilAnalisisDetailRead:
    """Execute Forward Chaining on validated facts for a court document."""
    hasil = service.run_analysis(id_dokumen, user)
    return HasilAnalisisDetailRead.model_validate(hasil)


@router.get("", response_model=list[HasilAnalisisRead])
def list_analyses(
    service: AnalysisSvc,
    user: CurrentUser,
) -> list[HasilAnalisisRead]:
    """Return owned analysis histories for Users, or all histories for Admins."""
    return [HasilAnalisisRead.model_validate(item) for item in service.list_analyses(user)]


@router.get("/{id_hasil_analisis}", response_model=HasilAnalisisDetailRead)
def get_analysis_detail(
    id_hasil_analisis: int,
    service: AnalysisSvc,
    user: CurrentUser,
) -> HasilAnalisisDetailRead:
    """Return a single analysis result together with all 11 verdicts."""
    hasil = service.get_analysis_detail(id_hasil_analisis, user)
    return HasilAnalisisDetailRead.model_validate(hasil)