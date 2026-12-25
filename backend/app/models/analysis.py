"""SQLAlchemy ORM models for Forward Chaining analysis results."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class AnalysisStatus(StrEnum):
    """Execution states for a Forward Chaining analysis run."""

    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class ReflectionStatus(StrEnum):
    """Determination outcomes for each Article 54(1) consideration."""

    REFLECTED = "Tercermin"
    NOT_REFLECTED = "Tidak Tercermin"


class HasilAnalisis(Base):
    """Represents the summary header of an expert system analysis on one document."""

    __tablename__ = "tbl_hasil_analisis"

    id_hasil_analisis: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_dokumen: Mapped[int] = mapped_column(
        ForeignKey("tbl_dokumen_putusan.id_dokumen", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status_analisis: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=AnalysisStatus.COMPLETED.value,
    )
    ringkasan: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    detail_list: Mapped[list["DetailHasilAnalisis"]] = relationship(
        back_populates="hasil_analisis",
        cascade="all, delete-orphan",
    )


class DetailHasilAnalisis(Base):
    """Represents the per-consideration Forward Chaining verdict and evidence."""

    __tablename__ = "tbl_detail_hasil_analisis"

    id_detail_hasil: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_hasil_analisis: Mapped[int] = mapped_column(
        ForeignKey("tbl_hasil_analisis.id_hasil_analisis", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    id_keadaan: Mapped[int] = mapped_column(
        ForeignKey("tbl_keadaan.id_keadaan", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    # Nullable because "Tidak Tercermin" rows have no fired rule.
    id_aturan: Mapped[int | None] = mapped_column(
        ForeignKey("tbl_aturan.id_aturan", ondelete="SET NULL"),
        nullable=True,
    )
    status_ketercerminan: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=ReflectionStatus.NOT_REFLECTED.value,
    )
    bukti_pendukung: Mapped[str] = mapped_column(Text, nullable=False, default="")

    hasil_analisis: Mapped[HasilAnalisis] = relationship(back_populates="detail_list")
    