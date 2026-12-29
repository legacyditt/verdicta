"""Business logic service for court document uploads, extraction, and fact review."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.core.exceptions import DomainError, ForbiddenError, NotFoundError
from app.core.security import AuthenticatedUser
from app.models.document import (
    DokumenPutusan,
    ExtractionStatus,
    FactValidationStatus,
    FaktaPutusan,
)
from app.repositories.document_repo import DocumentRepository
from app.repositories.knowledge_repo import KnowledgeRepository
from app.schemas.document import DokumenMetadataUpdate, FaktaCreate, FaktaUpdate
from app.services.extractor.mapper import parse_indonesian_date
from app.services.extractor.pipeline import PipelineOutput, run_extraction_pipeline
from app.services.storage_service import StorageService


class DocumentService:
    """Orchestrates document lifecycle, AI extraction, and fact validation."""

    def __init__(
        self,
        doc_repo: DocumentRepository,
        knowledge_repo: KnowledgeRepository,
        storage: StorageService,
        pipeline_runner: Callable[..., PipelineOutput] = run_extraction_pipeline,
    ) -> None:
        self._doc_repo = doc_repo
        self._knowledge_repo = knowledge_repo
        self._storage = storage
        self._pipeline_runner = pipeline_runner

    def _ensure_access(self, dokumen: DokumenPutusan, user: AuthenticatedUser) -> None:
        """Restrict document access to its owner or an Admin user."""
        if user.role != "admin" and dokumen.id_user != user.user_id:
            raise ForbiddenError("Anda tidak memiliki akses ke dokumen ini.")

    def list_documents(self, user: AuthenticatedUser) -> list[DokumenPutusan]:
        """Return all documents for Admins, or only owned documents for Users."""
        if user.role == "admin":
            return self._doc_repo.list_all()
        return self._doc_repo.list_by_user(user.user_id)

    def get_document(self, id_dokumen: int, user: AuthenticatedUser) -> DokumenPutusan:
        """Fetch a document header and enforce ownership checks."""
        dokumen = self._doc_repo.get_by_id(id_dokumen)
        if dokumen is None:
            raise NotFoundError(f"Dokumen dengan id {id_dokumen} tidak ditemukan.")
        self._ensure_access(dokumen, user)
        return dokumen

    def get_document_detail(self, id_dokumen: int, user: AuthenticatedUser) -> DokumenPutusan:
        """Fetch a document with all extracted facts and enforce ownership checks."""
        dokumen = self._doc_repo.get_by_id_with_facts(id_dokumen)
        if dokumen is None:
            raise NotFoundError(f"Dokumen dengan id {id_dokumen} tidak ditemukan.")
        self._ensure_access(dokumen, user)
        return dokumen

    def upload_document(
        self,
        original_filename: str,
        content: bytes,
        user: AuthenticatedUser,
    ) -> DokumenPutusan:
        """Persist an uploaded PDF/DOCX file and register its metadata row.

        Args:
            original_filename: Filename supplied by the client.
            content: Raw binary bytes of the uploaded document.
            user: Authenticated user uploading the document.

        Returns:
            DokumenPutusan: Newly persisted document in ``pending`` status.

        Raises:
            DomainError: If the file extension or content fails validation.
        """
        try:
            file_format, stored_path = self._storage.save_document(original_filename, content)
        except ValueError as exc:
            raise DomainError(str(exc)) from exc

        dokumen = DokumenPutusan(
            id_user=user.user_id,
            nama_file=Path(original_filename).name,
            format_file=file_format,
            file_path=stored_path,
            status_ekstraksi=ExtractionStatus.PENDING.value,
        )
        return self._doc_repo.create_document(dokumen)

    def extract_document(self, id_dokumen: int, user: AuthenticatedUser) -> DokumenPutusan:
        """Run the AI extraction pipeline and store mapped facts atomically.

        Args:
            id_dokumen: Primary key of the uploaded document.
            user: Authenticated user triggering extraction.

        Returns:
            DokumenPutusan: Updated document eagerly loaded with extracted facts.

        Raises:
            NotFoundError: If the document does not exist.
            ForbiddenError: If the caller is neither owner nor Admin.
            DomainError: If parsing or Gemini extraction fails.
        """
        dokumen = self.get_document(id_dokumen, user)
        dokumen.status_ekstraksi = ExtractionStatus.PROCESSING.value
        self._doc_repo.save_document(dokumen)

        try:
            file_path = self._storage.resolve_path(dokumen.file_path)
            output = self._pipeline_runner(
                file_path=file_path,
                api_key=settings.llm_api_key or None,
                model_name=settings.llm_model or None,
            )
        except Exception as exc:
            # Persist FAILED status so the UI shows a clear retry state instead of stuck PROCESSING.
            dokumen.status_ekstraksi = ExtractionStatus.FAILED.value
            self._doc_repo.save_document(dokumen)
            raise DomainError(f"Ekstraksi dokumen gagal: {exc}") from exc

        identitas = output.extraction_meta.result.identitas_putusan
        dokumen.nomor_putusan = identitas.nomor_putusan or None
        dokumen.tanggal_putusan = parse_indonesian_date(identitas.tanggal_putusan)
        dokumen.pengadilan = identitas.pengadilan or None
        dokumen.pasal_dakwaan = identitas.pasal_dakwaan or None
        dokumen.status_ekstraksi = (
            ExtractionStatus.NEEDS_REVIEW.value
            if output.extraction_meta.perlu_review_manual
            else ExtractionStatus.EXTRACTED.value
        )
        self._doc_repo.save_document(dokumen)

        indicator_map = {
            ind.kode_indikator: ind.id_indikator
            for ind in self._knowledge_repo.list_indikator()
        }
        new_facts = [
            FaktaPutusan(
                id_dokumen=dokumen.id_dokumen,
                id_indikator=indicator_map.get(mapped.kode_indikator),
                kode_fakta=mapped.kode_fakta,
                uraian_fakta=mapped.uraian_fakta,
                kutipan=mapped.kutipan,
                halaman=mapped.halaman,
                bagian_dokumen=mapped.bagian_dokumen,
                status_validasi=FactValidationStatus.PENDING.value,
            )
            for mapped in output.mapped_facts
        ]
        self._doc_repo.create_facts_bulk(new_facts)
        return self.get_document_detail(dokumen.id_dokumen, user)

    def update_metadata(
        self,
        id_dokumen: int,
        payload: DokumenMetadataUpdate,
        user: AuthenticatedUser,
    ) -> DokumenPutusan:
        """Partially update extracted case metadata for a document."""
        dokumen = self.get_document(id_dokumen, user)
        if payload.nomor_putusan is not None:
            dokumen.nomor_putusan = payload.nomor_putusan
        if payload.tanggal_putusan is not None:
            dokumen.tanggal_putusan = payload.tanggal_putusan
        if payload.pengadilan is not None:
            dokumen.pengadilan = payload.pengadilan
        if payload.pasal_dakwaan is not None:
            dokumen.pasal_dakwaan = payload.pasal_dakwaan
        return self._doc_repo.save_document(dokumen)

    def delete_document(self, id_dokumen: int, user: AuthenticatedUser) -> None:
        """Delete a document record and remove its physical file from storage."""
        dokumen = self.get_document(id_dokumen, user)
        stored_path = dokumen.file_path
        self._doc_repo.delete_document(dokumen)
        # Remove the disk file only after the DB delete succeeds to avoid orphan references.
        self._storage.delete_document(stored_path)

    # --- Facts ---

    def _validate_indicator(self, id_indikator: int | None) -> None:
        if id_indikator is not None and self._knowledge_repo.get_indikator_by_id(id_indikator) is None:
            raise NotFoundError(f"Indikator dengan id {id_indikator} tidak ditemukan.")

    def create_fact(
        self,
        id_dokumen: int,
        payload: FaktaCreate,
        user: AuthenticatedUser,
    ) -> FaktaPutusan:
        """Add a manual fact to an accessible document."""
        self.get_document(id_dokumen, user)
        self._validate_indicator(payload.id_indikator)

        fakta = FaktaPutusan(
            id_dokumen=id_dokumen,
            id_indikator=payload.id_indikator,
            kode_fakta=payload.kode_fakta,
            uraian_fakta=payload.uraian_fakta,
            kutipan=payload.kutipan,
            halaman=payload.halaman,
            bagian_dokumen=payload.bagian_dokumen,
            status_validasi=FactValidationStatus.VALID.value,
        )
        return self._doc_repo.create_fact(fakta)

    def update_fact(
        self,
        id_dokumen: int,
        id_fakta: int,
        payload: FaktaUpdate,
        user: AuthenticatedUser,
    ) -> FaktaPutusan:
        """Validate, edit, reject, or remap an extracted fact."""
        self.get_document(id_dokumen, user)
        fakta = self._doc_repo.get_fact_by_id(id_fakta)
        if fakta is None or fakta.id_dokumen != id_dokumen:
            raise NotFoundError(f"Fakta dengan id {id_fakta} tidak ditemukan.")

        self._validate_indicator(payload.id_indikator)
        update_data: dict[str, Any] = payload.model_dump(exclude_unset=True)
        for field_name, value in update_data.items():
            setattr(fakta, field_name, value)
        return self._doc_repo.save_fact(fakta)

    def delete_fact(self, id_dokumen: int, id_fakta: int, user: AuthenticatedUser) -> None:
        """Delete a fact belonging to an accessible document."""
        self.get_document(id_dokumen, user)
        fakta = self._doc_repo.get_fact_by_id(id_fakta)
        if fakta is None or fakta.id_fakta != id_fakta or fakta.id_dokumen != id_dokumen:
            raise NotFoundError(f"Fakta dengan id {id_fakta} tidak ditemukan.")
        self._doc_repo.delete_fact(fakta)