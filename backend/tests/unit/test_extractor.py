"""Unit tests for watermark cleaning, extraction schema validation, and fact mapping."""

from datetime import date

from app.services.extractor.extraction_schema import (
    EkstraksiPutusan,
    IdentitasPutusan,
    IndikasiPemaafanHakim,
    RingkasanPerkara,
    UnsurItem,
    UnsurPedomanPemidanaan,
    validate_extraction_consistency,
)
from app.services.extractor.mapper import map_extraction_to_facts, parse_indonesian_date
from app.services.extractor.watermark_cleaner import clean_pages


def _make_unsur(ditemukan: bool = False, kutipan: str | None = None, halaman: int | None = None) -> UnsurItem:
    return UnsurItem(ditemukan=ditemukan, kutipan=kutipan, halaman=halaman)


def _sample_extraction() -> EkstraksiPutusan:
    return EkstraksiPutusan(
        identitas_putusan=IdentitasPutusan(
            nomor_putusan="16/Pid.B/2026/PN Cbn",
            pengadilan="PN Cirebon",
            tanggal_putusan="15 Januari 2026",
            jenis_perkara="Kekerasan Seksual",
            pasal_dakwaan="Pasal 6 UU TPKS",
            nama_terdakwa="Terdakwa A",
        ),
        ringkasan_perkara=RingkasanPerkara(
            uraian_singkat_fakta="Ringkasan fakta.",
            dakwaan="Dakwaan primer.",
            tuntutan_jpu="5 tahun penjara.",
            amar_putusan="4 tahun penjara.",
        ),
        unsur_pedoman_pemidanaan=UnsurPedomanPemidanaan(
            bentuk_kesalahan=_make_unsur(True, "Terdakwa melakukan dengan sengaja.", 10),
            motif_dan_tujuan=_make_unsur(),
            sikap_batin_pelaku=_make_unsur(),
            direncanakan_atau_tidak=_make_unsur(),
            cara_melakukan_tindak_pidana=_make_unsur(True, "Pelaku menahan tangan korban.", 12),
            sikap_tindakan_setelah_kejadian=_make_unsur(),
            riwayat_hidup_keadaan_sosial_ekonomi=_make_unsur(),
            pengaruh_pidana_thd_masa_depan_pelaku=_make_unsur(),
            pengaruh_tindak_pidana_thd_korban=_make_unsur(),
            pemaafan_dari_korban=_make_unsur(),
            nilai_hukum_keadilan_masyarakat=_make_unsur(),
        ),
        faktor_memberatkan=[],
        faktor_meringankan=[],
        indikasi_pemaafan_hakim_pasal_54_ayat_2=IndikasiPemaafanHakim(ada_indikasi=False),
    )


def test_watermark_cleaner_strips_known_patterns() -> None:
    pages = [
        "Direktori Putusan Mahkamah Agung Republik Indonesia\nIsi putusan halaman 1.",
        "putusan.mahkamahagung.go.id\nIsi putusan halaman 2.",
    ]
    res = clean_pages(pages)
    assert res.page_results[0].cleaned_text == "Isi putusan halaman 1."
    assert res.page_results[1].cleaned_text == "Isi putusan halaman 2."


def test_validate_extraction_consistency_passes_and_catches_mismatch() -> None:
    valid_payload = _sample_extraction()
    assert validate_extraction_consistency(valid_payload).valid is True

    valid_payload.unsur_pedoman_pemidanaan.motif_dan_tujuan = UnsurItem(
        ditemukan=True,
        kutipan=None,
        halaman=None,
    )
    vr = validate_extraction_consistency(valid_payload)
    assert vr.valid is False
    assert len(vr.pelanggaran) == 1


def test_map_extraction_to_facts_and_date_parser() -> None:
    facts = map_extraction_to_facts(_sample_extraction())
    assert len(facts) == 2
    assert facts[0].kode_fakta == "F001"
    assert facts[0].kode_indikator == "I-K011"
    assert facts[1].kode_fakta == "F002"
    assert facts[1].kode_indikator == "I-K051"

    assert parse_indonesian_date("15 Januari 2026") == date(2026, 1, 15)
    assert parse_indonesian_date("2026-01-15") == date(2026, 1, 15)
