"""Database query repository for Keadaan, Indikator, and Aturan entities."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import Aturan, Indikator, Keadaan


class KnowledgeRepository:
    """Encapsulates SQLAlchemy persistence operations for the knowledge base."""

    def __init__(self, db: Session) -> None:
        self._db = db

    # --- Keadaan ---

    def list_keadaan(self) -> list[Keadaan]:
        """Return all considerations ordered by their code."""
        stmt = select(Keadaan).order_by(Keadaan.kode_keadaan)
        return list(self._db.scalars(stmt).all())

    def get_keadaan_by_id(self, id_keadaan: int) -> Keadaan | None:
        """Fetch a single consideration by primary key."""
        return self._db.get(Keadaan, id_keadaan)

    def get_keadaan_by_code(self, kode_keadaan: str) -> Keadaan | None:
        """Fetch a single consideration by unique code."""
        stmt = select(Keadaan).where(Keadaan.kode_keadaan == kode_keadaan)
        return self._db.scalar(stmt)

    def create_keadaan(self, keadaan: Keadaan) -> Keadaan:
        """Persist a new consideration row and refresh generated columns."""
        self._db.add(keadaan)
        self._db.commit()
        self._db.refresh(keadaan)
        return keadaan

    def save_keadaan(self, keadaan: Keadaan) -> Keadaan:
        """Commit in-place changes to an existing consideration row."""
        self._db.commit()
        self._db.refresh(keadaan)
        return keadaan

    def delete_keadaan(self, keadaan: Keadaan) -> None:
        """Delete a consideration row from the database."""
        self._db.delete(keadaan)
        self._db.commit()

    # --- Indikator ---

    def list_indikator(self) -> list[Indikator]:
        """Return all indicators ordered by their code."""
        stmt = select(Indikator).order_by(Indikator.kode_indikator)
        return list(self._db.scalars(stmt).all())

    def get_indikator_by_id(self, id_indikator: int) -> Indikator | None:
        """Fetch a single indicator by primary key."""
        return self._db.get(Indikator, id_indikator)

    def get_indikator_by_code(self, kode_indikator: str) -> Indikator | None:
        """Fetch a single indicator by unique code."""
        stmt = select(Indikator).where(Indikator.kode_indikator == kode_indikator)
        return self._db.scalar(stmt)

    def create_indikator(self, indikator: Indikator) -> Indikator:
        """Persist a new indicator row and refresh generated columns."""
        self._db.add(indikator)
        self._db.commit()
        self._db.refresh(indikator)
        return indikator

    def save_indikator(self, indikator: Indikator) -> Indikator:
        """Commit in-place changes to an existing indicator row."""
        self._db.commit()
        self._db.refresh(indikator)
        return indikator

    def delete_indikator(self, indikator: Indikator) -> None:
        """Delete an indicator row from the database."""
        self._db.delete(indikator)
        self._db.commit()

    # --- Aturan ---

    def list_aturan(self) -> list[Aturan]:
        """Return all IF-THEN rules ordered by their code."""
        stmt = select(Aturan).order_by(Aturan.kode_aturan)
        return list(self._db.scalars(stmt).all())

    def get_aturan_by_id(self, id_aturan: int) -> Aturan | None:
        """Fetch a single rule by primary key."""
        return self._db.get(Aturan, id_aturan)

    def get_aturan_by_code(self, kode_aturan: str) -> Aturan | None:
        """Fetch a single rule by unique code."""
        stmt = select(Aturan).where(Aturan.kode_aturan == kode_aturan)
        return self._db.scalar(stmt)

    def create_aturan(self, aturan: Aturan) -> Aturan:
        """Persist a new rule row and refresh generated columns."""
        self._db.add(aturan)
        self._db.commit()
        self._db.refresh(aturan)
        return aturan

    def save_aturan(self, aturan: Aturan) -> Aturan:
        """Commit in-place changes to an existing rule row."""
        self._db.commit()
        self._db.refresh(aturan)
        return aturan

    def delete_aturan(self, aturan: Aturan) -> None:
        """Delete a rule row from the database."""
        self._db.delete(aturan)
        self._db.commit()