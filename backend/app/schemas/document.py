"""Pydantic v2 schemas for court decision documents and extracted facts."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.document import ExtractionStatus, FactValidationStatus


class DokumenRead(BaseModel):
    """Serialized court decision document returned by API endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id_dokumen: int
    id_user: str
    nomor_putusan: str | None
    tanggal_putusan: date | None
    pengadilan: str | None
    pasal_dakwaan: str | None
    nama_file: str
    format_file: str
    status_ekstraksi: ExtractionStatus
    created_at: datetime


class DokumenMetadataUpdate(BaseModel):
    """Payload allowing users to correct extracted case metadata."""

    nomor_putusan: str | None = Field(default=None, max_length=100)
    tanggal_putusan: date | None = None
    pengadilan: str | None = Field(default=None, max_length=150)
    pasal_dakwaan: str | None = Field(default=None, max_length=255)


class FaktaCreate(BaseModel):
    """Payload to manually add a fact missed by the AI Extractor."""

    id_indikator: int | None = None
    kode_fakta: str = Field(min_length=2, max_length=20)
    uraian_fakta: str = Field(min_length=3)
    kutipan: str = ""
    halaman: int | None = Field(default=None, ge=1)
    bagian_dokumen: str | None = Field(default=None, max_length=100)


class FaktaUpdate(BaseModel):
    """Payload to validate, edit, reject, or remap an extracted fact."""

    id_indikator: int | None = None
    uraian_fakta: str | None = Field(default=None, min_length=3)
    kutipan: str | None = None
    halaman: int | None = Field(default=None, ge=1)
    bagian_dokumen: str | None = Field(default=None, max_length=100)
    status_validasi: FactValidationStatus | None = None


class FaktaRead(BaseModel):
    """Serialized court fact returned by API endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id_fakta: int
    id_dokumen: int
    id_indikator: int | None
    kode_fakta: str
    uraian_fakta: str
    kutipan: str
    halaman: int | None
    bagian_dokumen: str | None
    status_validasi: FactValidationStatus


class DokumenDetailRead(DokumenRead):
    """Document metadata paired with all extracted facts for review screens."""

    fakta_list: list[FaktaRead] = []