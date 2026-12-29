"""Pydantic v2 request and response schemas for the knowledge base API."""

from pydantic import BaseModel, ConfigDict, Field


class KeadaanCreate(BaseModel):
    """Payload to create a new Article 54(1) KUHP consideration."""

    kode_keadaan: str = Field(min_length=2, max_length=10)
    nama_keadaan: str = Field(min_length=3, max_length=150)
    deskripsi: str = ""


class KeadaanUpdate(BaseModel):
    """Payload to update an existing consideration."""

    nama_keadaan: str | None = Field(default=None, min_length=3, max_length=150)
    deskripsi: str | None = None


class KeadaanRead(BaseModel):
    """Serialized consideration returned by API endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id_keadaan: int
    kode_keadaan: str
    nama_keadaan: str
    deskripsi: str


class IndikatorCreate(BaseModel):
    """Payload to create a new indicator linked to a consideration."""

    id_keadaan: int
    kode_indikator: str = Field(min_length=2, max_length=20)
    definisi_indikator: str = Field(min_length=5)


class IndikatorUpdate(BaseModel):
    """Payload to update an existing indicator."""

    id_keadaan: int | None = None
    definisi_indikator: str | None = Field(default=None, min_length=5)


class IndikatorRead(BaseModel):
    """Serialized indicator returned by API endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id_indikator: int
    id_keadaan: int
    kode_indikator: str
    definisi_indikator: str


class AturanCreate(BaseModel):
    """Payload to create a new IF-THEN rule."""

    id_indikator: int
    id_keadaan: int
    kode_aturan: str = Field(min_length=2, max_length=20)
    kesimpulan: str = Field(min_length=3, max_length=150)


class AturanUpdate(BaseModel):
    """Payload to update an existing IF-THEN rule."""

    id_indikator: int | None = None
    id_keadaan: int | None = None
    kesimpulan: str | None = Field(default=None, min_length=3, max_length=150)


class AturanRead(BaseModel):
    """Serialized IF-THEN rule returned by API endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id_aturan: int
    id_indikator: int
    id_keadaan: int
    kode_aturan: str
    kesimpulan: str