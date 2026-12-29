"""HTTP router for court document uploads, extraction, and fact review."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Response, UploadFile, status

from app.core.config import settings
from app.deps import CurrentUser, DbSession
from app.repositories.document_repo import DocumentRepository
from app.repositories.knowledge_repo import KnowledgeRepository
from app.schemas.document import (
    DokumenDetailRead,
    DokumenMetadataUpdate,
    DokumenRead,
    FaktaCreate,
    FaktaRead,
    FaktaUpdate,
)
from app.services.document_service import DocumentService
from app.services.storage_service import StorageService

router = APIRouter(prefix="/documents", tags=["documents"])

# Enforce an explicit upload cap (25 MB) to protect server memory from huge payloads.
_MAX_UPLOAD_BYTES = 25 * 1024 * 1024


def get_document_service(db: DbSession) -> DocumentService:
    """Build a request-scoped ``DocumentService`` with its required collaborators."""
    return DocumentService(
        doc_repo=DocumentRepository(db),
        knowledge_repo=KnowledgeRepository(db),
        storage=StorageService(settings.storage_dir),
    )


DocumentSvc = Annotated[DocumentService, Depends(get_document_service)]


@router.get("", response_model=list[DokumenRead])
def list_documents(service: DocumentSvc, user: CurrentUser) -> list[DokumenRead]:
    """Return documents owned by the caller, or all documents for Admins."""
    return [DokumenRead.model_validate(item) for item in service.list_documents(user)]


@router.post("", response_model=DokumenRead, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: Annotated[UploadFile, File(...)],
    service: DocumentSvc,
    user: CurrentUser,
) -> DokumenRead:
    """Upload a PDF or DOCX court decision document for analysis."""
    content = await file.read(_MAX_UPLOAD_BYTES + 1)
    if len(content) > _MAX_UPLOAD_BYTES:
        return Response(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)  # type: ignore[return-value]

    dokumen = service.upload_document(
        original_filename=file.filename or "document.pdf",
        content=content,
        user=user,
    )
    return DokumenRead.model_validate(dokumen)


@router.get("/{id_dokumen}", response_model=DokumenDetailRead)
def get_document_detail(
    id_dokumen: int,
    service: DocumentSvc,
    user: CurrentUser,
) -> DokumenDetailRead:
    """Return document metadata together with all extracted facts."""
    dokumen = service.get_document_detail(id_dokumen, user)
    return DokumenDetailRead.model_validate(dokumen)


@router.post("/{id_dokumen}/extract", response_model=DokumenDetailRead)
def extract_document(
    id_dokumen: int,
    service: DocumentSvc,
    user: CurrentUser,
) -> DokumenDetailRead:
    """Trigger the PDF/DOCX parser and Gemini AI Extractor for a document."""
    dokumen = service.extract_document(id_dokumen, user)
    return DokumenDetailRead.model_validate(dokumen)


@router.patch("/{id_dokumen}", response_model=DokumenRead)
def update_document_metadata(
    id_dokumen: int,
    payload: DokumenMetadataUpdate,
    service: DocumentSvc,
    user: CurrentUser,
) -> DokumenRead:
    """Update extracted case metadata (case number, date, court, charges)."""
    dokumen = service.update_metadata(id_dokumen, payload, user)
    return DokumenRead.model_validate(dokumen)


@router.delete("/{id_dokumen}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    id_dokumen: int,
    service: DocumentSvc,
    user: CurrentUser,
) -> Response:
    """Delete a document, its facts, and its stored file."""
    service.delete_document(id_dokumen, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Nested Fact Review Endpoints ---


@router.post(
    "/{id_dokumen}/facts",
    response_model=FaktaRead,
    status_code=status.HTTP_201_CREATED,
)
def create_fact(
    id_dokumen: int,
    payload: FaktaCreate,
    service: DocumentSvc,
    user: CurrentUser,
) -> FaktaRead:
    """Manually add a fact missed by the AI Extractor."""
    fakta = service.create_fact(id_dokumen, payload, user)
    return FaktaRead.model_validate(fakta)


@router.patch("/{id_dokumen}/facts/{id_fakta}", response_model=FaktaRead)
def update_fact(
    id_dokumen: int,
    id_fakta: int,
    payload: FaktaUpdate,
    service: DocumentSvc,
    user: CurrentUser,
) -> FaktaRead:
    """Validate, edit, reject, or remap an extracted fact."""
    fakta = service.update_fact(id_dokumen, id_fakta, payload, user)
    return FaktaRead.model_validate(fakta)


@router.delete("/{id_dokumen}/facts/{id_fakta}", status_code=status.HTTP_204_NO_CONTENT)
def delete_fact(
    id_dokumen: int,
    id_fakta: int,
    service: DocumentSvc,
    user: CurrentUser,
) -> Response:
    """Delete a fact from a document."""
    service.delete_fact(id_dokumen, id_fakta, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)