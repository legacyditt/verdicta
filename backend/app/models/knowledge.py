"""SQLAlchemy ORM models for the expert system knowledge base."""

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Keadaan(Base):
    """Represents one of the 11 sentencing considerations in Article 54(1) KUHP."""

    __tablename__ = "tbl_keadaan"

    id_keadaan: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    kode_keadaan: Mapped[str] = mapped_column(String(10), unique=True, index=True, nullable=False)
    nama_keadaan: Mapped[str] = mapped_column(String(150), nullable=False)
    deskripsi: Mapped[str] = mapped_column(Text, nullable=False, default="")

    indikator_list: Mapped[list["Indikator"]] = relationship(
        back_populates="keadaan",
        cascade="all, delete-orphan",
    )
    aturan_list: Mapped[list["Aturan"]] = relationship(
        back_populates="keadaan",
        cascade="all, delete-orphan",
    )


class Indikator(Base):
    """Represents an observable fact indicator linked to a sentencing consideration."""

    __tablename__ = "tbl_indikator"

    id_indikator: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_keadaan: Mapped[int] = mapped_column(
        ForeignKey("tbl_keadaan.id_keadaan", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    kode_indikator: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    definisi_indikator: Mapped[str] = mapped_column(Text, nullable=False)

    keadaan: Mapped[Keadaan] = relationship(back_populates="indikator_list")
    aturan_list: Mapped[list["Aturan"]] = relationship(
        back_populates="indikator",
        cascade="all, delete-orphan",
    )


class Aturan(Base):
    """Represents a single-premise IF-THEN rule evaluated by Forward Chaining."""

    __tablename__ = "tbl_aturan"

    id_aturan: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_indikator: Mapped[int] = mapped_column(
        ForeignKey("tbl_indikator.id_indikator", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    id_keadaan: Mapped[int] = mapped_column(
        ForeignKey("tbl_keadaan.id_keadaan", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    kode_aturan: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    kesimpulan: Mapped[str] = mapped_column(String(150), nullable=False)

    indikator: Mapped[Indikator] = relationship(back_populates="aturan_list")
    keadaan: Mapped[Keadaan] = relationship(back_populates="aturan_list")