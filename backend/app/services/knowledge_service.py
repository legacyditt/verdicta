"""Business logic service for managing the Article 54(1) KUHP knowledge base."""

from app.core.exceptions import ConflictError, NotFoundError
from app.models.knowledge import Aturan, Indikator, Keadaan
from app.repositories.knowledge_repo import KnowledgeRepository
from app.schemas.knowledge import (
    AturanCreate,
    AturanUpdate,
    IndikatorCreate,
    IndikatorUpdate,
    KeadaanCreate,
    KeadaanUpdate,
)


class KnowledgeService:
    """Orchestrates validation and CRUD rules for Keadaan, Indikator, and Aturan.

    Raises domain exceptions from ``app.core.exceptions`` instead of FastAPI
    ``HTTPException`` so this layer remains decoupled from HTTP transport.
    """

    def __init__(self, repo: KnowledgeRepository) -> None:
        self._repo = repo

    # --- Keadaan ---

    def list_keadaan(self) -> list[Keadaan]:
        """Return all Article 54(1) considerations ordered by code."""
        return self._repo.list_keadaan()

    def get_keadaan(self, id_keadaan: int) -> Keadaan:
        """Retrieve a single consideration or raise if missing.

        Args:
            id_keadaan: Primary key of the consideration.

        Returns:
            Keadaan: The matching consideration entity.

        Raises:
            NotFoundError: If no consideration exists with ``id_keadaan``.
        """
        keadaan = self._repo.get_keadaan_by_id(id_keadaan)
        if keadaan is None:
            raise NotFoundError(f"Keadaan dengan id {id_keadaan} tidak ditemukan.")
        return keadaan

    def create_keadaan(self, payload: KeadaanCreate) -> Keadaan:
        """Create a new consideration after ensuring its code is unique.

        Args:
            payload: Validated creation schema.

        Returns:
            Keadaan: The newly persisted consideration entity.

        Raises:
            ConflictError: If ``kode_keadaan`` is already registered.
        """
        if self._repo.get_keadaan_by_code(payload.kode_keadaan) is not None:
            raise ConflictError(f"Kode keadaan '{payload.kode_keadaan}' sudah digunakan.")

        keadaan = Keadaan(
            kode_keadaan=payload.kode_keadaan,
            nama_keadaan=payload.nama_keadaan,
            deskripsi=payload.deskripsi,
        )
        return self._repo.create_keadaan(keadaan)

    def update_keadaan(self, id_keadaan: int, payload: KeadaanUpdate) -> Keadaan:
        """Partially update an existing consideration.

        Args:
            id_keadaan: Primary key of the consideration to update.
            payload: Fields to modify; omitted fields remain unchanged.

        Returns:
            Keadaan: The updated consideration entity.

        Raises:
            NotFoundError: If the consideration does not exist.
        """
        keadaan = self.get_keadaan(id_keadaan)
        # Apply only fields explicitly supplied so omitted optional fields are preserved.
        if payload.nama_keadaan is not None:
            keadaan.nama_keadaan = payload.nama_keadaan
        if payload.deskripsi is not None:
            keadaan.deskripsi = payload.deskripsi
        return self._repo.save_keadaan(keadaan)

    def delete_keadaan(self, id_keadaan: int) -> None:
        """Delete an existing consideration.

        Args:
            id_keadaan: Primary key of the consideration to remove.

        Raises:
            NotFoundError: If the consideration does not exist.
        """
        keadaan = self.get_keadaan(id_keadaan)
        self._repo.delete_keadaan(keadaan)

    # --- Indikator ---

    def list_indikator(self) -> list[Indikator]:
        """Return all indicators ordered by code."""
        return self._repo.list_indikator()

    def get_indikator(self, id_indikator: int) -> Indikator:
        """Retrieve a single indicator or raise if missing.

        Args:
            id_indikator: Primary key of the indicator.

        Returns:
            Indikator: The matching indicator entity.

        Raises:
            NotFoundError: If no indicator exists with ``id_indikator``.
        """
        indikator = self._repo.get_indikator_by_id(id_indikator)
        if indikator is None:
            raise NotFoundError(f"Indikator dengan id {id_indikator} tidak ditemukan.")
        return indikator

    def create_indikator(self, payload: IndikatorCreate) -> Indikator:
        """Create a new indicator linked to an existing consideration.

        Args:
            payload: Validated creation schema.

        Returns:
            Indikator: The newly persisted indicator entity.

        Raises:
            NotFoundError: If the referenced ``id_keadaan`` does not exist.
            ConflictError: If ``kode_indikator`` is already registered.
        """
        # Verify parent Keadaan exists before insert to return a clear 404 instead of DB error.
        self.get_keadaan(payload.id_keadaan)
        if self._repo.get_indikator_by_code(payload.kode_indikator) is not None:
            raise ConflictError(f"Kode indikator '{payload.kode_indikator}' sudah digunakan.")

        indikator = Indikator(
            id_keadaan=payload.id_keadaan,
            kode_indikator=payload.kode_indikator,
            definisi_indikator=payload.definisi_indikator,
        )
        return self._repo.create_indikator(indikator)

    def update_indikator(self, id_indikator: int, payload: IndikatorUpdate) -> Indikator:
        """Partially update an existing indicator.

        Args:
            id_indikator: Primary key of the indicator to update.
            payload: Fields to modify; omitted fields remain unchanged.

        Returns:
            Indikator: The updated indicator entity.

        Raises:
            NotFoundError: If the indicator or new parent ``id_keadaan`` does not exist.
        """
        indikator = self.get_indikator(id_indikator)
        if payload.id_keadaan is not None:
            self.get_keadaan(payload.id_keadaan)
            indikator.id_keadaan = payload.id_keadaan
        if payload.definisi_indikator is not None:
            indikator.definisi_indikator = payload.definisi_indikator
        return self._repo.save_indikator(indikator)

    def delete_indikator(self, id_indikator: int) -> None:
        """Delete an existing indicator.

        Args:
            id_indikator: Primary key of the indicator to remove.

        Raises:
            NotFoundError: If the indicator does not exist.
        """
        indikator = self.get_indikator(id_indikator)
        self._repo.delete_indikator(indikator)

    # --- Aturan ---

    def list_aturan(self) -> list[Aturan]:
        """Return all IF-THEN rules ordered by code."""
        return self._repo.list_aturan()

    def get_aturan(self, id_aturan: int) -> Aturan:
        """Retrieve a single rule or raise if missing.

        Args:
            id_aturan: Primary key of the rule.

        Returns:
            Aturan: The matching rule entity.

        Raises:
            NotFoundError: If no rule exists with ``id_aturan``.
        """
        aturan = self._repo.get_aturan_by_id(id_aturan)
        if aturan is None:
            raise NotFoundError(f"Aturan dengan id {id_aturan} tidak ditemukan.")
        return aturan

    def create_aturan(self, payload: AturanCreate) -> Aturan:
        """Create a new IF-THEN rule after checking references and code uniqueness.

        Args:
            payload: Validated creation schema.

        Returns:
            Aturan: The newly persisted rule entity.

        Raises:
            NotFoundError: If ``id_indikator`` or ``id_keadaan`` does not exist.
            ConflictError: If ``kode_aturan`` is already registered.
        """
        self.get_indikator(payload.id_indikator)
        self.get_keadaan(payload.id_keadaan)
        if self._repo.get_aturan_by_code(payload.kode_aturan) is not None:
            raise ConflictError(f"Kode aturan '{payload.kode_aturan}' sudah digunakan.")

        aturan = Aturan(
            id_indikator=payload.id_indikator,
            id_keadaan=payload.id_keadaan,
            kode_aturan=payload.kode_aturan,
            kesimpulan=payload.kesimpulan,
        )
        return self._repo.create_aturan(aturan)

    def update_aturan(self, id_aturan: int, payload: AturanUpdate) -> Aturan:
        """Partially update an existing IF-THEN rule.

        Args:
            id_aturan: Primary key of the rule to update.
            payload: Fields to modify; omitted fields remain unchanged.

        Returns:
            Aturan: The updated rule entity.

        Raises:
            NotFoundError: If the rule or any updated foreign key does not exist.
        """
        aturan = self.get_aturan(id_aturan)
        if payload.id_indikator is not None:
            self.get_indikator(payload.id_indikator)
            aturan.id_indikator = payload.id_indikator
        if payload.id_keadaan is not None:
            self.get_keadaan(payload.id_keadaan)
            aturan.id_keadaan = payload.id_keadaan
        if payload.kesimpulan is not None:
            aturan.kesimpulan = payload.kesimpulan
        return self._repo.save_aturan(aturan)

    def delete_aturan(self, id_aturan: int) -> None:
        """Delete an existing IF-THEN rule.

        Args:
            id_aturan: Primary key of the rule to remove.

        Raises:
            NotFoundError: If the rule does not exist.
        """
        aturan = self.get_aturan(id_aturan)
        self._repo.delete_aturan(aturan)