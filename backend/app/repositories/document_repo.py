"""Database query repository for court decision documents and extracted facts."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.document import DokumenPutusan, FaktaPutusan


class DocumentRepository:
    """Encapsulates SQLAlchemy persistence operations for documents and facts."""

    def __init__(self, db: Session) -> None:
        self._db = db

    # --- DokumenPutusan ---

    def list_by_user(self, id_user: str) -> list[DokumenPutusan]:
        """Return documents owned by a specific user, newest first."""
        stmt = (
            select(DokumenPutusan)
            .where(DokumenPutusan.id_user == id_user)
            .order_by(DokumenPutusan.created_at.desc())
        )
        return list(self._db.scalars(stmt).all())

    def list_all(self) -> list[DokumenPutusan]:
        """Return all uploaded documents across users, newest first (Admin view)."""
        stmt = select(DokumenPutusan).order_by(DokumenPutusan.created_at.desc())
        return list(self._db.scalars(stmt).all())

    def get_by_id(self, id_dokumen: int) -> DokumenPutusan | None:
        """Fetch a single document by primary key without eagerly loading facts."""
        return self._db.get(DokumenPutusan, id_dokumen)

    def get_by_id_with_facts(self, id_dokumen: int) -> DokumenPutusan | None:
        """Fetch a single document along with its extracted facts in two queries.

        Uses ``selectinload`` so the caller avoids lazy-loading issues after the
        session closes and prevents N+1 query overhead.
        """
        stmt = (
            select(DokumenPutusan)
            .options(selectinload(DokumenPutusan.fakta_list))
            .where(DokumenPutusan.id_dokumen == id_dokumen)
        )
        return self._db.scalar(stmt)

    def create_document(self, dokumen: DokumenPutusan) -> DokumenPutusan:
        """Persist a new court document record and refresh generated fields."""
        self._db.add(dokumen)
        self._db.commit()
        self._db.refresh(dokumen)
        return dokumen

    def save_document(self, dokumen: DokumenPutusan) -> DokumenPutusan:
        """Commit in-place changes to an existing court document record."""
        self._db.commit()
        self._db.refresh(dokumen)
        return dokumen

    def delete_document(self, dokumen: DokumenPutusan) -> None:
        """Delete a court document record (cascades to its facts)."""
        self._db.delete(dokumen)
        self._db.commit()

    # --- FaktaPutusan ---

    def list_facts_by_document(self, id_dokumen: int) -> list[FaktaPutusan]:
        """Return all facts belonging to a document ordered by fact code."""
        stmt = (
            select(FaktaPutusan)
            .where(FaktaPutusan.id_dokumen == id_dokumen)
            .order_by(FaktaPutusan.kode_fakta)
        )
        return list(self._db.scalars(stmt).all())

    def get_fact_by_id(self, id_fakta: int) -> FaktaPutusan | None:
        """Fetch a single fact by primary key."""
        return self._db.get(FaktaPutusan, id_fakta)

    def create_fact(self, fakta: FaktaPutusan) -> FaktaPutusan:
        """Persist a single fact record and refresh generated fields."""
        self._db.add(fakta)
        self._db.commit()
        self._db.refresh(fakta)
        return fakta

    def create_facts_bulk(self, facts: list[FaktaPutusan]) -> list[FaktaPutusan]:
        """Persist multiple extracted facts in a single database transaction.

        Args:
            facts: List of ORM fact instances to insert together.

        Returns:
            list[FaktaPutusan]: Persisted fact records with generated primary keys.
        """
        if not facts:
            return []
        self._db.add_all(facts)
        # Commit all facts atomically so a failure never leaves half-extracted data.
        self._db.commit()
        for fact in facts:
            self._db.refresh(fact)
        return facts

    def save_fact(self, fakta: FaktaPutusan) -> FaktaPutusan:
        """Commit in-place changes to an existing fact record."""
        self._db.commit()
        self._db.refresh(fakta)
        return fakta

    def delete_fact(self, fakta: FaktaPutusan) -> None:
        """Delete a single fact record."""
        self._db.delete(fakta)
        self._db.commit()