"""Pure-Python Forward Chaining inference engine for Article 54(1) KUHP."""

from collections import defaultdict

from app.services.inference.types import (
    InferenceResult,
    InferenceRule,
    KeadaanSpec,
    KeadaanVerdict,
    ValidatedFact,
)


def _format_evidence(fact: ValidatedFact) -> str:
    """Format a validated fact into a human-readable citation string."""
    page_info = f"Hal. {fact.halaman}" if fact.halaman is not None else "Hal. -"
    quote = fact.kutipan.strip() or fact.uraian_fakta.strip()
    return f'[{fact.kode_fakta} | {page_info}] "{quote}"'


def run_forward_chaining(
    facts: list[ValidatedFact],
    rules: list[InferenceRule],
    keadaan_list: list[KeadaanSpec],
) -> InferenceResult:
    """Execute iterative Forward Chaining from validated facts to sentencing states.

    Args:
        facts: User-validated facts mapped to indicator codes.
        rules: Active IF-THEN rules from the knowledge base.
        keadaan_list: Target Article 54(1) KUHP considerations to evaluate.

    Returns:
        InferenceResult: Per-consideration verdicts, fired rules, working memory,
        and summary text.
    """
    working_memory: set[str] = set()
    evidence_by_code: dict[str, list[str]] = defaultdict(list)

    for fact in facts:
        working_memory.add(fact.kode_indikator)
        evidence_by_code[fact.kode_indikator].append(_format_evidence(fact))

    fired_rules: list[str] = []
    fired_set: set[str] = set()
    rule_for_conclusion: dict[str, str] = {}

    # Repeat until a full pass adds no new conclusions to working memory.
    while True:
        changed = False
        for rule in rules:
            if rule.kode_aturan in fired_set:
                continue
            if rule.premise_code not in working_memory:
                continue

            fired_set.add(rule.kode_aturan)
            fired_rules.append(rule.kode_aturan)
            rule_for_conclusion.setdefault(rule.conclusion_code, rule.kode_aturan)

            # Propagate supporting quotes across chained rules for auditability.
            for ev in evidence_by_code.get(rule.premise_code, []):
                if ev not in evidence_by_code[rule.conclusion_code]:
                    evidence_by_code[rule.conclusion_code].append(ev)

            if rule.conclusion_code not in working_memory:
                working_memory.add(rule.conclusion_code)
                changed = True

        if not changed:
            break

    verdicts: list[KeadaanVerdict] = []
    reflected_count = 0

    for keadaan in keadaan_list:
        if keadaan.kode_keadaan in working_memory:
            reflected_count += 1
            verdicts.append(
                KeadaanVerdict(
                    kode_keadaan=keadaan.kode_keadaan,
                    nama_keadaan=keadaan.nama_keadaan,
                    status="Tercermin",
                    kode_aturan=rule_for_conclusion.get(keadaan.kode_keadaan),
                    bukti_pendukung=" | ".join(evidence_by_code.get(keadaan.kode_keadaan, [])),
                )
            )
        else:
            verdicts.append(
                KeadaanVerdict(
                    kode_keadaan=keadaan.kode_keadaan,
                    nama_keadaan=keadaan.nama_keadaan,
                    status="Tidak Tercermin",
                    kode_aturan=None,
                    bukti_pendukung="",
                )
            )

    summary = (
        f"{reflected_count} dari {len(keadaan_list)} keadaan Pasal 54 ayat (1) KUHP "
        "tercermin dalam putusan."
    )

    return InferenceResult(
        verdicts=verdicts,
        fired_rules=fired_rules,
        working_memory=frozenset(working_memory),
        summary=summary,
    )