"""Business logic service orchestrating Forward Chaining analysis and recaps."""

from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.security import AuthenticatedUser
from app.models.analysis import AnalysisStatus, DetailHasilAnalisis, HasilAnalisis
from app.models.document import FactValidationStatus
from app.repositories.analysis_repo import AnalysisRepository
from app.repositories.document_repo import DocumentRepository
from app.repositories.knowledge_repo import KnowledgeRepository
from app.schemas.analysis import PeriodRecapRead
from app.services.inference.engine import run_forward_chaining
from app.services.inference.types import InferenceRule, KeadaanSpec, ValidatedFact
from app.services.report.recap import build_period_recap

# Only facts reviewed and accepted by the user may enter Forward Chaining.
_ACCEPTED_FACT_STATUSES = {
    FactValidationStatus.VALID.value,
    FactValidationStatus.EDITED.value,
}


class AnalysisService:
    """Runs Forward Chaining on validated facts and exposes analysis histories."""

    def __init__(
        self,
        analysis_repo: AnalysisRepository,
        doc_repo: DocumentRepository,
        knowledge_repo: KnowledgeRepository,
    ) -> None:
        self._analysis_repo = analysis_repo
        self._doc_repo = doc_repo
        self._knowledge_repo = knowledge_repo

    def run_analysis(self, id_dokumen: int, user: AuthenticatedUser) -> HasilAnalisis:
        """Execute Forward Chaining for a document and persist its 11 verdicts.

        Args:
            id_dokumen: Primary key of the document to analyze.
            user: Authenticated caller triggering the analysis.

        Returns:
            HasilAnalisis: Saved analysis header eagerly loaded with 11 details.

        Raises:
            NotFoundError: If the document does not exist.
            ForbiddenError: If the caller is neither the owner nor an Admin.
        """
        dokumen = self._doc_repo.get_by_id_with_facts(id_dokumen)
        if dokumen is None:
            raise NotFoundError(f"Dokumen dengan id {id_dokumen} tidak ditemukan.")
        if user.role != "admin" and dokumen.id_user != user.user_id:
            raise ForbiddenError("Anda tidak memiliki akses ke dokumen ini.")

        keadaan_models = self._knowledge_repo.list_keadaan()
        indikator_models = self._knowledge_repo.list_indikator()
        aturan_models = self._knowledge_repo.list_aturan()

        keadaan_id_by_code = {k.kode_keadaan: k.id_keadaan for k in keadaan_models}
        keadaan_code_by_id = {k.id_keadaan: k.kode_keadaan for k in keadaan_models}
        indikator_code_by_id = {i.id_indikator: i.kode_indikator for i in indikator_models}
        aturan_id_by_code = {a.kode_aturan: a.id_aturan for a in aturan_models}

        # Translate accepted ORM facts into pure-Python inference inputs.
        validated_facts = [
            ValidatedFact(
                kode_fakta=f.kode_fakta,
                kode_indikator=indikator_code_by_id[f.id_indikator],
                uraian_fakta=f.uraian_fakta,
                kutipan=f.kutipan,
                halaman=f.halaman,
            )
            for f in dokumen.fakta_list
            if (
                f.status_validasi in _ACCEPTED_FACT_STATUSES
                and f.id_indikator is not None
                and f.id_indikator in indikator_code_by_id
            )
        ]

        rules = [
            InferenceRule(
                kode_aturan=a.kode_aturan,
                premise_code=indikator_code_by_id[a.id_indikator],
                conclusion_code=keadaan_code_by_id[a.id_keadaan],
                kesimpulan=a.kesimpulan,
            )
            for a in aturan_models
            if a.id_indikator in indikator_code_by_id and a.id_keadaan in keadaan_code_by_id
        ]

        keadaan_specs = [
            KeadaanSpec(kode_keadaan=k.kode_keadaan, nama_keadaan=k.nama_keadaan)
            for k in keadaan_models
        ]

        inference = run_forward_chaining(
            facts=validated_facts,
            rules=rules,
            keadaan_list=keadaan_specs,
        )

        hasil = HasilAnalisis(
            id_dokumen=dokumen.id_dokumen,
            status_analisis=AnalysisStatus.COMPLETED.value,
            ringkasan=inference.summary,
        )
        details = [
            DetailHasilAnalisis(
                id_keadaan=keadaan_id_by_code[verdict.kode_keadaan],
                id_aturan=(
                    aturan_id_by_code.get(verdict.kode_aturan)
                    if verdict.kode_aturan is not None
                    else None
                ),
                status_ketercerminan=verdict.status,
                bukti_pendukung=verdict.bukti_pendukung,
            )
            for verdict in inference.verdicts
        ]
        return self._analysis_repo.create_with_details(hasil, details)

    def list_analyses(self, user: AuthenticatedUser) -> list[HasilAnalisis]:
        """Return all analysis headers for Admins, or owned histories for Users."""
        if user.role == "admin":
            return self._analysis_repo.list_all()
        return self._analysis_repo.list_by_user(user.user_id)

    def get_analysis_detail(
        self,
        id_hasil_analisis: int,
        user: AuthenticatedUser,
    ) -> HasilAnalisis:
        """Fetch an analysis result with its 11 details after enforcing ownership."""
        hasil = self._analysis_repo.get_by_id_with_details(id_hasil_analisis)
        if hasil is None:
            raise NotFoundError(f"Hasil analisis dengan id {id_hasil_analisis} tidak ditemukan.")

        dokumen = self._doc_repo.get_by_id(hasil.id_dokumen)
        if user.role != "admin" and (dokumen is None or dokumen.id_user != user.user_id):
            raise ForbiddenError("Anda tidak memiliki akses ke hasil analisis ini.")
        return hasil

    def get_period_recap(self) -> PeriodRecapRead:
        """Compute reflection frequencies and percentages across KUHP periods."""
        keadaan_refs = [
            (k.id_keadaan, k.kode_keadaan, k.nama_keadaan)
            for k in self._knowledge_repo.list_keadaan()
        ]
        rows = self._analysis_repo.list_recap_rows()
        return build_period_recap(keadaan_refs=keadaan_refs, rows=rows)