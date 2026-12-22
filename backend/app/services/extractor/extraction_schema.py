"""Pydantic response schemas for structured court verdict extraction via Gemini."""

from __future__ import annotations

from pydantic import BaseModel


class UnsurItem(BaseModel):
    """Evaluation of a single sentencing guideline element with verbatim evidence."""

    ditemukan: bool
    kutipan: str | None = None
    halaman: int | None = None
    catatan_konteks: str | None = None


class UnsurPedomanPemidanaan(BaseModel):
    """Fixed 11-field object matching Article 54(1) of Law No. 1/2023 (KUHP).

    Keeping fields flat (instead of a dynamic list) enforces exact key names
    via Gemini's constrained ``response_schema`` generation.
    """

    bentuk_kesalahan: UnsurItem
    motif_dan_tujuan: UnsurItem
    sikap_batin_pelaku: UnsurItem
    direncanakan_atau_tidak: UnsurItem
    cara_melakukan_tindak_pidana: UnsurItem
    sikap_tindakan_setelah_kejadian: UnsurItem
    riwayat_hidup_keadaan_sosial_ekonomi: UnsurItem
    pengaruh_pidana_thd_masa_depan_pelaku: UnsurItem
    pengaruh_tindak_pidana_thd_korban: UnsurItem
    pemaafan_dari_korban: UnsurItem
    nilai_hukum_keadilan_masyarakat: UnsurItem

    def as_list(self) -> list[dict[str, object]]:
        """Return all 11 elements as a list of dictionaries for UI rendering."""
        return [{"unsur": k, **v} for k, v in self.model_dump().items()]

    def count_ditemukan(self) -> int:
        """Count how many of the 11 elements were found in the verdict."""
        items = [
            self.bentuk_kesalahan,
            self.motif_dan_tujuan,
            self.sikap_batin_pelaku,
            self.direncanakan_atau_tidak,
            self.cara_melakukan_tindak_pidana,
            self.sikap_tindakan_setelah_kejadian,
            self.riwayat_hidup_keadaan_sosial_ekonomi,
            self.pengaruh_pidana_thd_masa_depan_pelaku,
            self.pengaruh_tindak_pidana_thd_korban,
            self.pemaafan_dari_korban,
            self.nilai_hukum_keadilan_masyarakat,
        ]
        return sum(1 for item in items if item.ditemukan)


class IdentitasPutusan(BaseModel):
    """Formal case metadata extracted from the court verdict."""

    nomor_putusan: str
    pengadilan: str
    tanggal_putusan: str
    jenis_perkara: str
    pasal_dakwaan: str
    nama_terdakwa: str


class RingkasanPerkara(BaseModel):
    """Concise summary of facts, charges, prosecution demand, and ruling."""

    uraian_singkat_fakta: str
    dakwaan: str
    tuntutan_jpu: str
    amar_putusan: str


class FaktorItem(BaseModel):
    """Explicit aggravating or mitigating factor stated by the judge."""

    kutipan: str
    halaman: int


class IndikasiPemaafanHakim(BaseModel):
    """Evaluation of judicial pardon (rechterlijke pardon) under Article 54(2)."""

    ada_indikasi: bool
    kutipan: str | None = None
    halaman: int | None = None


class EkstraksiPutusan(BaseModel):
    """Root structured output schema passed to Gemini ``response_schema``."""

    identitas_putusan: IdentitasPutusan
    ringkasan_perkara: RingkasanPerkara
    unsur_pedoman_pemidanaan: UnsurPedomanPemidanaan
    faktor_memberatkan: list[FaktorItem]
    faktor_meringankan: list[FaktorItem]
    indikasi_pemaafan_hakim_pasal_54_ayat_2: IndikasiPemaafanHakim


class ValidationResult:
    """Consistency check result for extracted ``UnsurItem`` evidence fields."""

    def __init__(self) -> None:
        self.valid: bool = True
        self.pelanggaran: list[str] = []

    def __bool__(self) -> bool:
        return self.valid


def validate_extraction_consistency(result: EkstraksiPutusan) -> ValidationResult:
    """Verify that ``ditemukan`` agrees with ``kutipan`` and ``halaman``.

    Run post-parse rather than inside a Pydantic validator so the model remains
    valid as a strict Gemini ``response_schema``.

    Args:
        result: Parsed extraction payload returned by Gemini.

    Returns:
        ValidationResult: Validation flag and list of field-level violations.
    """
    vr = ValidationResult()
    unsur_obj = result.unsur_pedoman_pemidanaan

    for field_name, unsur_item in unsur_obj.model_dump().items():
        ditemukan = unsur_item["ditemukan"]
        kutipan = unsur_item["kutipan"]
        halaman = unsur_item["halaman"]

        if ditemukan and (kutipan is None or halaman is None):
            vr.valid = False
            vr.pelanggaran.append(
                f"{field_name}: ditemukan=True tapi kutipan={kutipan!r} / halaman={halaman!r}"
            )
        elif not ditemukan and (kutipan is not None or halaman is not None):
            vr.valid = False
            vr.pelanggaran.append(
                f"{field_name}: ditemukan=False tapi kutipan={kutipan!r} / halaman={halaman!r}"
            )

    return vr


PutusanExtractionResult = EkstraksiPutusan
