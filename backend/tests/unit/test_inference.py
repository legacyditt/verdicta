"""Unit tests for the pure-Python Forward Chaining inference engine."""

from app.services.inference.engine import run_forward_chaining
from app.services.inference.types import InferenceRule, KeadaanSpec, ValidatedFact


def _default_keadaan() -> list[KeadaanSpec]:
    return [
        KeadaanSpec(kode_keadaan=f"K{i:02d}", nama_keadaan=f"Keadaan {i:02d}")
        for i in range(1, 12)
    ]


def _default_rules() -> list[InferenceRule]:
    return [
        InferenceRule(
            kode_aturan=f"R{i:02d}",
            premise_code=f"I-K{i:02d}1",
            conclusion_code=f"K{i:02d}",
            kesimpulan=f"K{i:02d} Teridentifikasi",
        )
        for i in range(1, 12)
    ]


def test_forward_chaining_matches_proposal_p001() -> None:
    """Verify P001 example from Proposal Table 3.6 (5 reflected, 6 not reflected)."""
    facts = [
        ValidatedFact(
            kode_fakta="F001",
            kode_indikator="I-K011",
            uraian_fakta="Terdakwa melakukan perbuatan dengan sengaja.",
            kutipan="menimbang terdakwa terbukti melakukan dengan sengaja",
            halaman=12,
        ),
        ValidatedFact(
            kode_fakta="F002",
            kode_indikator="I-K021",
            uraian_fakta="Terdakwa sakit hati terhadap korban.",
            kutipan="terdakwa merasa sakit hati",
            halaman=13,
        ),
        ValidatedFact(
            kode_fakta="F003",
            kode_indikator="I-K061",
            uraian_fakta="Terdakwa mengakui perbuatannya di persidangan.",
            kutipan="terdakwa mengakui terus terang",
            halaman=15,
        ),
        ValidatedFact(
            kode_fakta="F004",
            kode_indikator="I-K091",
            uraian_fakta="Korban mengalami trauma psikologis.",
            kutipan="korban mengalami trauma psikis",
            halaman=18,
        ),
        ValidatedFact(
            kode_fakta="F005",
            kode_indikator="I-K071",
            uraian_fakta="Terdakwa belum pernah dijatuhi pidana sebelumnya.",
            kutipan="terdakwa belum pernah dihukum",
            halaman=20,
        ),
    ]

    result = run_forward_chaining(
        facts=facts,
        rules=_default_rules(),
        keadaan_list=_default_keadaan(),
    )

    by_code = {v.kode_keadaan: v for v in result.verdicts}
    reflected = {code for code, v in by_code.items() if v.status == "Tercermin"}
    not_reflected = {code for code, v in by_code.items() if v.status == "Tidak Tercermin"}

    assert reflected == {"K01", "K02", "K06", "K07", "K09"}
    assert not_reflected == {"K03", "K04", "K05", "K08", "K10", "K11"}
    assert by_code["K01"].kode_aturan == "R01"
    assert "menimbang terdakwa terbukti melakukan dengan sengaja" in by_code["K01"].bukti_pendukung
    assert by_code["K03"].kode_aturan is None
    assert set(result.fired_rules) == {"R01", "R02", "R06", "R07", "R09"}


def test_forward_chaining_iterative_working_memory() -> None:
    """Verify multi-step chaining where one fired rule enables another."""
    facts = [
        ValidatedFact(
            kode_fakta="F001",
            kode_indikator="I-K011",
            uraian_fakta="Fakta awal kesengajaan.",
            kutipan="dilakukan dengan sengaja",
            halaman=5,
        )
    ]
    rules = [
        InferenceRule(
            kode_aturan="R_INTERMEDIATE",
            premise_code="I-K011",
            conclusion_code="DERIVED_INTENT",
            kesimpulan="Kesengajaan terderivasi",
        ),
        InferenceRule(
            kode_aturan="R01",
            premise_code="DERIVED_INTENT",
            conclusion_code="K01",
            kesimpulan="K01 Teridentifikasi",
        ),
    ]
    keadaan_list = [KeadaanSpec(kode_keadaan="K01", nama_keadaan="Bentuk kesalahan")]

    result = run_forward_chaining(facts=facts, rules=rules, keadaan_list=keadaan_list)

    assert result.fired_rules == ["R_INTERMEDIATE", "R01"]
    assert "DERIVED_INTENT" in result.working_memory
    assert result.verdicts[0].status == "Tercermin"
    assert result.verdicts[0].kode_aturan == "R01"


def test_forward_chaining_empty_facts_all_not_reflected() -> None:
    """Verify zero facts yields all 11 states as Tidak Tercermin."""
    result = run_forward_chaining(
        facts=[],
        rules=_default_rules(),
        keadaan_list=_default_keadaan(),
    )

    assert result.fired_rules == []
    assert len(result.verdicts) == 11
    assert all(v.status == "Tidak Tercermin" for v in result.verdicts)
    assert all(v.kode_aturan is None for v in result.verdicts)