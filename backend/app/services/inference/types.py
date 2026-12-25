"""Pure domain data structures for the Forward Chaining inference engine."""

from dataclasses import dataclass
from typing import Literal

VerdictStatus = Literal["Tercermin", "Tidak Tercermin"]


@dataclass(frozen=True)
class ValidatedFact:
    """User-validated legal fact mapped to an indicator code."""

    kode_fakta: str
    kode_indikator: str
    uraian_fakta: str
    kutipan: str
    halaman: int | None = None


@dataclass(frozen=True)
class InferenceRule:
    """Single-premise IF-THEN rule loaded from the knowledge base."""

    kode_aturan: str
    premise_code: str
    conclusion_code: str
    kesimpulan: str


@dataclass(frozen=True)
class KeadaanSpec:
    """Reference definition of one Article 54(1) KUHP consideration."""

    kode_keadaan: str
    nama_keadaan: str


@dataclass(frozen=True)
class KeadaanVerdict:
    """Inference outcome for a single consideration with supporting evidence."""

    kode_keadaan: str
    nama_keadaan: str
    status: VerdictStatus
    kode_aturan: str | None
    bukti_pendukung: str


@dataclass(frozen=True)
class InferenceResult:
    """Complete output of a Forward Chaining execution."""

    verdicts: list[KeadaanVerdict]
    fired_rules: list[str]
    working_memory: frozenset[str]
    summary: str