"""Detect and remove watermark lines from extracted court document text.

Uses a non-destructive two-stage heuristic (frequency analysis across pages
and known Supreme Court regex patterns) and preserves removed lines for auditability.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field

# Minimum pages before applying frequency analysis so short docs are not over-stripped.
MIN_PAGES_FOR_FREQ = 3

_WATERMARK_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"direktori\s+putusan", re.IGNORECASE),
    re.compile(r"mahkamah\s+agung\s+republik\s+indonesia", re.IGNORECASE),
    re.compile(r"putusan\.mahkamahagung\.go\.id", re.IGNORECASE),
    re.compile(r"kepaniteraan\s+mahkamah\s+agung", re.IGNORECASE),
    re.compile(r"hkama\s*h\s*a\s*g\s*u\s*n\s*g", re.IGNORECASE),
    re.compile(r"mahkamahagung\.go\.id", re.IGNORECASE),
    re.compile(r"disclaimer\s*kepaniteraan", re.IGNORECASE),
    re.compile(r"telp\s*\.?\s*\(021\)", re.IGNORECASE),
]


@dataclass
class CleanResult:
    """Cleaning output for a single page."""

    page: int
    cleaned_lines: list[str]
    removed_lines: list[str]

    @property
    def cleaned_text(self) -> str:
        """Return joined cleaned text with normalized whitespace."""
        return _normalise_whitespace("\n".join(self.cleaned_lines))

    @property
    def removed_text(self) -> str:
        """Return removed watermark lines joined by newlines."""
        return "\n".join(self.removed_lines)


@dataclass
class DocumentCleanResult:
    """Aggregated watermark cleaning result across an entire document."""

    page_results: list[CleanResult]
    watermark_candidates: set[str] = field(default_factory=set)
    regex_matches: list[str] = field(default_factory=list)
    threshold_used: float = 0.4


def clean_pages(
    pages_text: list[str],
    threshold: float = 0.4,
    extra_patterns: list[re.Pattern[str]] | None = None,
    normalise_unicode: bool = True,
) -> DocumentCleanResult:
    """Remove watermark lines from per-page extracted text.

    Args:
        pages_text: Extracted text strings ordered by page.
        threshold: Minimum fraction of pages (0.0-1.0) a line must appear on
            to be flagged by frequency analysis.
        extra_patterns: Optional additional compiled regex patterns to strip.
        normalise_unicode: Whether to apply NFKC Unicode normalization before matching.

    Returns:
        DocumentCleanResult: Per-page cleaned results and detected watermark metadata.
    """
    if not pages_text:
        return DocumentCleanResult(page_results=[], threshold_used=threshold)

    patterns = list(_WATERMARK_PATTERNS)
    if extra_patterns:
        patterns.extend(extra_patterns)

    pages_lines: list[list[str]] = []
    for raw in pages_text:
        if normalise_unicode:
            raw = unicodedata.normalize("NFKC", raw)
        pages_lines.append([ln.strip() for ln in raw.splitlines()])

    line_counter: Counter[str] = Counter()
    for page_lines in pages_lines:
        seen_on_page: set[str] = set()
        for ln in page_lines:
            if ln and ln not in seen_on_page:
                line_counter[ln] += 1
                seen_on_page.add(ln)

    total_pages = len(pages_text)
    if total_pages >= MIN_PAGES_FOR_FREQ:
        freq_threshold = max(1.0, total_pages * threshold)
        freq_watermarks: set[str] = {
            ln for ln, count in line_counter.items() if count >= freq_threshold
        }
    else:
        freq_watermarks = set()

    page_results: list[CleanResult] = []
    regex_match_set: set[str] = set()

    for page_idx, page_lines in enumerate(pages_lines):
        cleaned: list[str] = []
        removed: list[str] = []

        for ln in page_lines:
            if not ln:
                # Preserve blank lines to keep paragraph boundaries intact.
                cleaned.append(ln)
                continue

            flagged = ln in freq_watermarks
            if not flagged:
                for pat in patterns:
                    if pat.search(ln):
                        flagged = True
                        regex_match_set.add(ln)
                        break

            if flagged:
                removed.append(ln)
            else:
                cleaned.append(ln)

        page_results.append(
            CleanResult(
                page=page_idx + 1,
                cleaned_lines=cleaned,
                removed_lines=removed,
            )
        )

    return DocumentCleanResult(
        page_results=page_results,
        watermark_candidates=freq_watermarks,
        regex_matches=list(regex_match_set),
        threshold_used=threshold,
    )


def clean_single_page(
    text: str,
    watermark_candidates: set[str] | None = None,
    extra_patterns: list[re.Pattern[str]] | None = None,
    normalise_unicode: bool = True,
) -> CleanResult:
    """Clean a single page using a pre-computed watermark candidate set.

    Args:
        text: Raw extracted text for one page.
        watermark_candidates: Known repeated watermark lines from a prior pass.
        extra_patterns: Optional additional compiled regex patterns.
        normalise_unicode: Whether to apply NFKC Unicode normalization.

    Returns:
        CleanResult: Cleaned page result (caller sets the 1-indexed page number).
    """
    result = clean_pages(
        pages_text=[text],
        threshold=1.1,  # Disable frequency filtering for single-page input.
        extra_patterns=extra_patterns,
        normalise_unicode=normalise_unicode,
    )
    cr = result.page_results[0]

    if watermark_candidates:
        final_cleaned: list[str] = []
        extra_removed: list[str] = []
        for ln in cr.cleaned_lines:
            if ln.strip() in watermark_candidates:
                extra_removed.append(ln)
            else:
                final_cleaned.append(ln)
        cr.cleaned_lines = final_cleaned
        cr.removed_lines.extend(extra_removed)

    return cr


def is_likely_watermark_line(
    line: str,
    extra_patterns: list[re.Pattern[str]] | None = None,
) -> bool:
    """Check whether a single line matches known watermark regex patterns.

    Args:
        line: Single text line to inspect.
        extra_patterns: Optional additional compiled regex patterns.

    Returns:
        bool: True if the line matches any watermark pattern.
    """
    patterns = list(_WATERMARK_PATTERNS)
    if extra_patterns:
        patterns.extend(extra_patterns)
    line_norm = unicodedata.normalize("NFKC", line.strip())
    return any(pat.search(line_norm) for pat in patterns)


def _normalise_whitespace(text: str) -> str:
    """Collapse excessive blank lines and strip trailing spaces."""
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    return text.strip()
