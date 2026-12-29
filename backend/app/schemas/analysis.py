"""Pydantic v2 schemas for Forward Chaining analysis results and recaps."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.analysis import AnalysisStatus, ReflectionStatus


class DetailHasilAnalisisRead(BaseModel):
    """Serialized per-consideration verdict produced by Forward Chaining."""

    model_config = ConfigDict(from_attributes=True)

    id_detail_hasil: int
    id_hasil_analisis: int
    id_keadaan: int
    id_aturan: int | None
    status_ketercerminan: ReflectionStatus
    bukti_pendukung: str


class HasilAnalisisRead(BaseModel):
    """Summary header of an analysis run for history and list views."""

    model_config = ConfigDict(from_attributes=True)

    id_hasil_analisis: int
    id_dokumen: int
    status_analisis: AnalysisStatus
    ringkasan: str
    created_at: datetime


class HasilAnalisisDetailRead(HasilAnalisisRead):
    """Complete analysis result including all 11 Article 54(1) KUHP verdicts."""

    detail_list: list[DetailHasilAnalisisRead] = []


class PeriodRecapItem(BaseModel):
    """Reflection frequency and percentage for one consideration across periods."""

    id_keadaan: int
    kode_keadaan: str
    nama_keadaan: str
    sebelum_tercermin: int
    sebelum_tidak_tercermin: int
    sebelum_persentase: float
    sesudah_tercermin: int
    sesudah_tidak_tercermin: int
    sesudah_persentase: float


class PeriodRecapRead(BaseModel):
    """Aggregated recap comparing rulings before and from 2 January 2026."""

    cutoff_date: str
    total_sebelum: int
    total_sesudah: int
    items: list[PeriodRecapItem]