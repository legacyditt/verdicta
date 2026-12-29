"""Pure-Python period recap calculator comparing KUHP sentencing periods."""

from collections import defaultdict
from datetime import date

from app.schemas.analysis import PeriodRecapItem, PeriodRecapRead

# Effective date of Law No. 1 of 2023 (New Indonesian Criminal Code / KUHP).
KUHP_EFFECTIVE_DATE = date(2026, 1, 2)


def _calc_percentage(reflected: int, total: int) -> float:
    """Compute a rounded reflection percentage, returning 0.0 when total is zero."""
    if total == 0:
        return 0.0
    return round((reflected / total) * 100.0, 2)


def build_period_recap(
    keadaan_refs: list[tuple[int, str, str]],
    rows: list[tuple[int, int, date, str]],
    cutoff_date: date = KUHP_EFFECTIVE_DATE,
) -> PeriodRecapRead:
    """Aggregate reflection frequencies and percentages across two ruling periods.

    Args:
        keadaan_refs: Ordered master list of ``(id_keadaan, kode_keadaan, nama_keadaan)``.
        rows: Completed verdict tuples of
            ``(id_dokumen, id_keadaan, tanggal_putusan, status_ketercerminan)``.
        cutoff_date: Boundary date separating pre-KUHP and post-KUHP rulings.

    Returns:
        PeriodRecapRead: Period document totals and per-consideration statistics.
    """
    before_docs: set[int] = set()
    after_docs: set[int] = set()

    # Map id_keadaan -> [sebelum_tercermin, sebelum_tidak, sesudah_tercermin, sesudah_tidak].
    counts: dict[int, list[int]] = defaultdict(lambda: [0, 0, 0, 0])

    for id_dokumen, id_keadaan, tanggal_putusan, status in rows:
        is_before = tanggal_putusan < cutoff_date
        if is_before:
            before_docs.add(id_dokumen)
            idx_offset = 0
        else:
            after_docs.add(id_dokumen)
            idx_offset = 2

        if status == "Tercermin":
            counts[id_keadaan][idx_offset] += 1
        else:
            counts[id_keadaan][idx_offset + 1] += 1

    items: list[PeriodRecapItem] = []
    for id_keadaan, kode_keadaan, nama_keadaan in keadaan_refs:
        bef_ref, bef_not, aft_ref, aft_not = counts[id_keadaan]
        items.append(
            PeriodRecapItem(
                id_keadaan=id_keadaan,
                kode_keadaan=kode_keadaan,
                nama_keadaan=nama_keadaan,
                sebelum_tercermin=bef_ref,
                sebelum_tidak_tercermin=bef_not,
                sebelum_persentase=_calc_percentage(bef_ref, bef_ref + bef_not),
                sesudah_tercermin=aft_ref,
                sesudah_tidak_tercermin=aft_not,
                sesudah_persentase=_calc_percentage(aft_ref, aft_ref + aft_not),
            )
        )

    return PeriodRecapRead(
        cutoff_date=cutoff_date.isoformat(),
        total_sebelum=len(before_docs),
        total_sesudah=len(after_docs),
        items=items,
    )