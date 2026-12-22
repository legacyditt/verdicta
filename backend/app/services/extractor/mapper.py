"""Map Gemini extraction output to Verdicta indicator codes and fact records."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from app.services.extractor.extraction_schema import EkstraksiPutusan, UnsurItem

# Maps fixed schema field names to Verdicta knowledge-base indicator codes.
UNSUR_TO_INDICATOR_MAP: dict[str, tuple[str, str]] = {
    "bentuk_kesalahan": ("K01", "I-K011"),
    "motif_dan_tujuan": ("K02", "I-K021"),
    "sikap_batin_pelaku": ("K03", "I-K031"),
    "direncanakan_atau_tidak": ("K04", "I-K041"),
    "cara_melakukan_tindak_pidana": ("K05", "I-K051"),
    "sikap_tindakan_setelah_kejadian": ("K06", "I-K061"),
    "riwayat_hidup_keadaan_sosial_ekonomi": ("K07", "I-K071"),
    "pengaruh_pidana_thd_masa_depan_pelaku": ("K08", "I-K081"),
    "pengaruh_tindak_pidana_thd_korban": ("K09", "I-K091"),
    "pemaafan_dari_korban": ("K10", "I-K101"),
    "nilai_hukum_keadilan_masyarakat": ("K11", "I-K111"),
}

_INDONESIAN_MONTHS: dict[str, int] = {
    "januari": 1,
    "februari": 2,
    "maret": 3,
    "april": 4,
    "mei": 5,
    "juni": 6,
    "juli": 7,
    "agustus": 8,
    "september": 9,
    "oktober": 10,
    "november": 11,
    "desember": 12,
}


@dataclass(frozen=True)
class MappedFact:
    """Normalized fact ready to be persisted into ``tbl_fakta_putusan``."""

    kode_fakta: str
    kode_keadaan: str
    kode_indikator: str
    uraian_fakta: str
    kutipan: str
    halaman: int | None
    bagian_dokumen: str | None


def parse_indonesian_date(raw_date: str | None) -> date | None:
    """Parse common Indonesian or ISO court decision date strings into ``date``.

    Args:
        raw_date: Date string such as ``"15 Januari 2026"`` or ``"2026-01-15"``.

    Returns:
        date | None: Parsed date object, or None if parsing fails.
    """
    if not raw_date or not raw_date.strip():
        return None

    cleaned = raw_date.strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue

    parts = cleaned.lower().replace(",", "").split()
    if len(parts) == 3 and parts[1] in _INDONESIAN_MONTHS:
        try:
            day = int(parts[0])
            month = _INDONESIAN_MONTHS[parts[1]]
            year = int(parts[2])
            return date(year, month, day)
        except ValueError:
            return None

    return None


def map_extraction_to_facts(extraction: EkstraksiPutusan) -> list[MappedFact]:
    """Convert found elements from ``EkstraksiPutusan`` into ``MappedFact`` records.

    Args:
        extraction: Structured extraction output returned by Gemini.

    Returns:
        list[MappedFact]: Sequentially coded facts (``F001``, ``F002``, ...)
        for every element marked ``ditemukan=True``.
    """
    mapped: list[MappedFact] = []
    unsur_model = extraction.unsur_pedoman_pemidanaan
    counter = 1

    for field_name, (kode_keadaan, kode_indikator) in UNSUR_TO_INDICATOR_MAP.items():
        item: UnsurItem = getattr(unsur_model, field_name)
        if not item.ditemukan:
            continue

        uraian = item.catatan_konteks.strip() if item.catatan_konteks else (item.kutipan or "")
        mapped.append(
            MappedFact(
                kode_fakta=f"F{counter:03d}",
                kode_keadaan=kode_keadaan,
                kode_indikator=kode_indikator,
                uraian_fakta=uraian,
                kutipan=item.kutipan or "",
                halaman=item.halaman,
                bagian_dokumen=item.catatan_konteks,
            )
        )
        counter += 1

    return mapped
