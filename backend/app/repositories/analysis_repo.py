"""Database query repository for Forward Chaining analysis results and recaps."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.analysis import AnalysisStatus, DetailHasilAnalisis, HasilAnalisis
from app.models.document import DokumenPutusan


class AnalysisRepository:
    """Encapsulates SQLAlchemy persistence operations for analysis runs."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def list_by_user(self, id_user: str) -> list[HasilAnalisis]:
        """Return analysis headers for documents owned by a specific user."""
        stmt = (
            select(HasilAnalisis)
            .join(DokumenPutusan, HasilAnalisis.id_dokumen == DokumenPutusan.id_dokumen)
            .where(DokumenPutusan.id_user == id_user)
            .order_by(HasilAnalisis.created_at.desc())
        )
        return list(self._db.scalars(stmt).all())

    def list_all(self) -> list[HasilAnalisis]:
        """Return all analysis headers across users, newest first (Admin view)."""
        stmt = select(HasilAnalisis).order_by(HasilAnalisis.created_at.desc())
        return list(self._db.scalars(stmt).all())

    def get_by_id_with_details(self, id_hasil_analisis: int) -> HasilAnalisis | None:
        """Fetch an analysis header together with all 11 consideration verdicts."""
        stmt = (
            select(HasilAnalisis)
            .options(selectinload(HasilAnalisis.detail_list))
            .where(HasilAnalisis.id_hasil_analisis == id_hasil_analisis)
        )
        return self._db.scalar(stmt)

    def get_latest_for_document(self, id_dokumen: int) -> HasilAnalisis | None:
        """Return the most recent analysis header recorded for a document."""
        stmt = (
            select(HasilAnalisis)
            .options(selectinload(HasilAnalisis.detail_list))
            .where(HasilAnalisis.id_dokumen == id_dokumen)
            .order_by(HasilAnalisis.created_at.desc())
            .limit(1)
        )
        return self._db.scalar(stmt)

    def create_with_details(
        self,
        hasil: HasilAnalisis,
        details: list[DetailHasilAnalisis],
    ) -> HasilAnalisis:
        """Persist an analysis header and its 11 detail rows atomically.

        Args:
            hasil: Unpersisted ``HasilAnalisis`` header instance.
            details: Per-consideration ``DetailHasilAnalisis`` rows to attach.

        Returns:
            HasilAnalisis: Saved header with populated primary key and ``detail_list``.
        """
        self._db.add(hasil)
        # Flush generates hasil.id_hasil_analisis before linking child detail rows.
        self._db.flush()
        for detail in details:
            detail.id_hasil_analisis = hasil.id_hasil_analisis
        self._db.add_all(details)
        self._db.commit()
        return self.get_by_id_with_details(hasil.id_hasil_analisis) or hasil

    def list_recap_rows(self) -> list[tuple[int, int, date, str]]:
        """Fetch completed analysis verdict rows paired with ruling dates.

        Returns:
            list[tuple[int, int, date, str]]: Tuples of
            ``(id_dokumen, id_keadaan, tanggal_putusan, status_ketercerminan)``
            for completed runs whose document has a non-null ``tanggal_putusan``.
        """
        stmt = (
            select(
                HasilAnalisis.id_dokumen,
                DetailHasilAnalisis.id_keadaan,
                DokumenPutusan.tanggal_putusan,
                DetailHasilAnalisis.status_ketercerminan,
            )
            .join(
                DetailHasilAnalisis,
                HasilAnalisis.id_hasil_analisis == DetailHasilAnalisis.id_hasil_analisis,
            )
            .join(
                DokumenPutusan,
                HasilAnalisis.id_dokumen == DokumenPutusan.id_dokumen,
            )
            .where(
                HasilAnalisis.status_analisis == AnalysisStatus.COMPLETED.value,
                DokumenPutusan.tanggal_putusan.is_not(None),
            )
        )
        return [(row[0], row[1], row[2], row[3]) for row in self._db.execute(stmt).all()]