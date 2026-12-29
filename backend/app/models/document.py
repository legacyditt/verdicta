"""SQLAlchemy ORM models for uploaded court rulings and extracted facts."""

from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ExtractionStatus(StrEnum):
    """Processing lifecycle states for an uploaded court document."""

    PENDING = "pending"
    PROCESSING = "processing"
    EXTRACTED = "extracted"
    NEEDS_REVIEW = "needs_review"
    FAILED = "failed"


class FactValidationStatus(StrEnum):
    """User review states for facts produced by the AI Extractor."""

    PENDING = "pending"
    VALID = "valid"
    EDITED = "edited"
    REJECTED = "rejected"


class DokumenPutusan(Base):
    """Represents an uploaded PDF or DOCX court decision document."""

    __tablename__ = "tbl_dokumen_putusan"

    id_dokumen: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # Better Auth owns user accounts and issues string IDs; no FK to legacy tbl_user.
    id_user: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    # Nullable until AI extraction or manual input populates case metadata.
    nomor_putusan: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    tanggal_putusan: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    pengadilan: Mapped[str | None] = mapped_column(String(150), nullable=True)
    pasal_dakwaan: Mapped[str | None] = mapped_column(String(255), nullable=True)
    nama_file: Mapped[str] = mapped_column(String(255), nullable=False)
    format_file: Mapped[str] = mapped_column(String(10), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    status_ekstraksi: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=ExtractionStatus.PENDING.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    fakta_list: Mapped[list["FaktaPutusan"]] = relationship(
        back_populates="dokumen",
        cascade="all, delete-orphan",
    )


class FaktaPutusan(Base):
    """Represents an individual legal fact extracted from a court ruling."""

    __tablename__ = "tbl_fakta_putusan"

    id_fakta: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_dokumen: Mapped[int] = mapped_column(
        ForeignKey("tbl_dokumen_putusan.id_dokumen", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # SET NULL preserves facts if an indicator is later removed by Admin.
    id_indikator: Mapped[int | None] = mapped_column(
        ForeignKey("tbl_indikator.id_indikator", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    kode_fakta: Mapped[str] = mapped_column(String(20), nullable=False)
    uraian_fakta: Mapped[str] = mapped_column(Text, nullable=False)
    kutipan: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # DOCX files lack native page numbers, so this may be null.
    halaman: Mapped[int | None] = mapped_column(Integer, nullable=True)
    bagian_dokumen: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status_validasi: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=FactValidationStatus.PENDING.value,
    )

    dokumen: Mapped[DokumenPutusan] = relationship(back_populates="fakta_list")