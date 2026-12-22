"""Two-stage PDF text extractor with rotation filtering and watermark cleaning."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.services.extractor.watermark_cleaner import clean_pages

logger = logging.getLogger(__name__)

GARBLED_RATIO_THRESHOLD = 0.40
MIN_TEXT_LENGTH = 10

ExtractionMethod = str


@dataclass
class PageResult:
    """Extraction result for a single PDF page."""

    page: int
    text: str
    raw_text: str
    method: ExtractionMethod
    low_confidence: bool = False
    needs_review: bool = False
    error: str | None = None
    removed_watermark_lines: list[str] = field(default_factory=list)
    filtered_non_upright_chars_count: int = 0


@dataclass
class PdfExtractionResult:
    """Aggregated extraction result for an entire PDF document."""

    source_file: str
    extractor_version: str
    total_pages: int
    pages: list[PageResult]
    watermark_patterns_detected: list[str]
    summary: dict[str, int]

    def to_dict(self) -> dict[str, Any]:
        """Serialize the extraction result into a plain dictionary."""
        return {
            "source_file": self.source_file,
            "extractor_version": self.extractor_version,
            "total_pages": self.total_pages,
            "pages": [
                {
                    "page": p.page,
                    "text": p.text,
                    "raw_text": p.raw_text,
                    "method": p.method,
                    "low_confidence": p.low_confidence,
                    "needs_review": p.needs_review,
                    "error": p.error,
                    "removed_watermark_lines": p.removed_watermark_lines,
                    "filtered_non_upright_chars_count": p.filtered_non_upright_chars_count,
                }
                for p in self.pages
            ],
            "watermark_patterns_detected": self.watermark_patterns_detected,
            "summary": self.summary,
        }


def is_upright_char(obj: dict[str, Any]) -> bool:
    """Determine whether a pdfplumber character object is upright text.

    Diagonal Supreme Court watermarks use rotated transformation matrices where
    shear/rotation terms ``b`` and ``c`` are non-zero.

    Args:
        obj: Character dictionary emitted by pdfplumber.

    Returns:
        bool: True if the object is upright or not a character token.
    """
    if obj.get("object_type") != "char":
        return True

    if not obj.get("upright", True):
        return False

    matrix = obj.get("matrix")
    if matrix and len(matrix) >= 4:
        b = matrix[1]
        c = matrix[2]
        if abs(b) > 0.05 or abs(c) > 0.05:
            return False

    return True


def _non_alphanum_ratio(text: str) -> float:
    """Compute the fraction of non-alphanumeric characters in text."""
    if not text:
        return 1.0
    non_alnum = sum(1 for ch in text if not ch.isalnum() and ch not in " \n\t")
    return non_alnum / len(text)


def _is_quality_ok(
    text: str,
    min_length: int = MIN_TEXT_LENGTH,
    garbled_threshold: float = GARBLED_RATIO_THRESHOLD,
) -> bool:
    """Return True if extracted text meets minimum length and readability checks."""
    stripped = text.strip()
    if len(stripped) < min_length:
        return False
    ratio = _non_alphanum_ratio(stripped)
    if ratio > garbled_threshold:
        logger.debug("Quality check failed: non-alphanum ratio=%.2f", ratio)
        return False
    return True


def _extract_page_pdfplumber(
    pdf: Any,
    page_number: int,
    min_length: int = MIN_TEXT_LENGTH,
    garbled_threshold: float = GARBLED_RATIO_THRESHOLD,
) -> tuple[str, str, int, bool]:
    """Extract upright text from a single page using pdfplumber."""
    try:
        page = pdf.pages[page_number]
        chars = getattr(page, "chars", [])
        total_chars = len(chars)

        non_upright_count = 0
        if total_chars > 0:
            upright_chars = [c for c in chars if is_upright_char(c)]
            non_upright_count = total_chars - len(upright_chars)

        raw_text = page.extract_text(x_tolerance=3, y_tolerance=3) or ""
        if non_upright_count > 0:
            filtered_page = page.filter(is_upright_char)
            upright_text = filtered_page.extract_text(x_tolerance=3, y_tolerance=3) or ""
        else:
            upright_text = raw_text

        ok = _is_quality_ok(upright_text, min_length=min_length, garbled_threshold=garbled_threshold)
        return upright_text, raw_text, non_upright_count, ok
    except Exception as exc:  # noqa: BLE001
        logger.warning("pdfplumber page %d error: %s", page_number + 1, exc)
        return "", "", 0, False


def _extract_page_pymupdf(
    doc: Any,
    page_number: int,
    min_length: int = MIN_TEXT_LENGTH,
    garbled_threshold: float = GARBLED_RATIO_THRESHOLD,
) -> tuple[str, str, int, bool]:
    """Extract upright text from a single page using PyMuPDF (fitz)."""
    try:
        page = doc[page_number]
        raw_text = page.get_text("text") or ""

        page_dict = page.get_text("dict")
        unrotated_lines: list[str] = []
        non_upright_count = 0

        for block in page_dict.get("blocks", []):
            if block.get("type") == 0:
                for line in block.get("lines", []):
                    dir_vec = line.get("dir", (1, 0))
                    is_line_upright = abs(dir_vec[1]) < 0.05
                    line_text = "".join(span.get("text", "") for span in line.get("spans", []))

                    if is_line_upright:
                        unrotated_lines.append(line_text)
                    else:
                        non_upright_count += len(line_text)

        upright_text = "\n".join(unrotated_lines) if unrotated_lines else raw_text
        ok = _is_quality_ok(upright_text, min_length=min_length, garbled_threshold=garbled_threshold)
        return upright_text, raw_text, non_upright_count, ok
    except Exception as exc:  # noqa: BLE001
        logger.warning("PyMuPDF page %d error: %s", page_number + 1, exc)
        return "", "", 0, False


class PdfExtractor:
    """Two-stage PDF text extractor with automatic watermark removal."""

    VERSION = "1.0.0"

    def __init__(
        self,
        watermark_threshold: float = 0.40,
        garbled_ratio_threshold: float = GARBLED_RATIO_THRESHOLD,
        min_text_length: int = MIN_TEXT_LENGTH,
    ) -> None:
        """Initialize the PDF extractor.

        Args:
            watermark_threshold: Fraction of pages required for frequency watermark detection.
            garbled_ratio_threshold: Maximum tolerated ratio of non-alphanumeric chars.
            min_text_length: Minimum stripped character length to accept a page.
        """
        self.watermark_threshold = watermark_threshold
        self.garbled_ratio_threshold = garbled_ratio_threshold
        self.min_text_length = min_text_length

    def extract(self, pdf_path: str | Path) -> PdfExtractionResult:
        """Extract and clean text from a PDF file page by page.

        Args:
            pdf_path: Path to the input PDF file.

        Returns:
            PdfExtractionResult: Cleaned per-page text and extraction summary.

        Raises:
            FileNotFoundError: If ``pdf_path`` does not exist.
            ValueError: If ``pdf_path`` does not have a ``.pdf`` extension.
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"File not found: {pdf_path}")
        if pdf_path.suffix.lower() != ".pdf":
            raise ValueError(f"Not a PDF file: {pdf_path}")

        logger.info("Extracting PDF: %s", pdf_path.name)
        raw_pages, total_pages = self._extract_raw(pdf_path)

        all_upright_texts = [upright for upright, _, _, _, _ in raw_pages]
        clean_result = clean_pages(
            pages_text=all_upright_texts,
            threshold=self.watermark_threshold,
        )

        page_results: list[PageResult] = []
        for idx, (upright_text, raw_text, non_upright_cnt, method, err) in enumerate(raw_pages):
            cr = clean_result.page_results[idx]
            cleaned_text = cr.cleaned_text

            low_confidence = (
                method == "ocr"
                or (
                    method == "pymupdf"
                    and not _is_quality_ok(
                        upright_text,
                        min_length=self.min_text_length,
                        garbled_threshold=self.garbled_ratio_threshold,
                    )
                )
                or bool(err)
            )
            needs_review = (
                method in ("ocr", "failed")
                or (len(cleaned_text.strip()) < self.min_text_length and not err)
            )

            page_results.append(
                PageResult(
                    page=idx + 1,
                    text=cleaned_text,
                    raw_text=raw_text,
                    method=method,
                    low_confidence=low_confidence,
                    needs_review=needs_review,
                    error=err,
                    removed_watermark_lines=cr.removed_lines,
                    filtered_non_upright_chars_count=non_upright_cnt,
                )
            )

        wm_patterns = list(
            dict.fromkeys(list(clean_result.watermark_candidates) + clean_result.regex_matches)
        )

        return PdfExtractionResult(
            source_file=str(pdf_path),
            extractor_version=self.VERSION,
            total_pages=total_pages,
            pages=page_results,
            watermark_patterns_detected=wm_patterns,
            summary=self._build_summary(page_results),
        )

    def _extract_raw(
        self,
        pdf_path: Path,
    ) -> tuple[list[tuple[str, str, int, ExtractionMethod, str | None]], int]:
        """Run pdfplumber with PyMuPDF fallback across all PDF pages."""
        import fitz
        import pdfplumber

        pages_data: list[tuple[str, str, int, ExtractionMethod, str | None]] = []

        with pdfplumber.open(pdf_path) as plumber_pdf, fitz.open(str(pdf_path)) as fitz_doc:
            total_pages = len(plumber_pdf.pages)
            logger.info("Total pages: %d", total_pages)

            for i in range(total_pages):
                upright_text, raw_text, non_upright_cnt, ok = _extract_page_pdfplumber(
                    plumber_pdf,
                    i,
                    min_length=self.min_text_length,
                    garbled_threshold=self.garbled_ratio_threshold,
                )
                if ok:
                    pages_data.append((upright_text, raw_text, non_upright_cnt, "pdfplumber", None))
                    continue

                logger.debug("Page %d: pdfplumber quality low, trying PyMuPDF", i + 1)
                upright_text2, raw_text2, non_upright_cnt2, ok2 = _extract_page_pymupdf(
                    fitz_doc,
                    i,
                    min_length=self.min_text_length,
                    garbled_threshold=self.garbled_ratio_threshold,
                )
                if ok2:
                    pages_data.append((upright_text2, raw_text2, non_upright_cnt2, "pymupdf", None))
                else:
                    best_upright = (
                        upright_text2 if len(upright_text2) >= len(upright_text) else upright_text
                    )
                    best_raw = raw_text2 if len(raw_text2) >= len(raw_text) else raw_text
                    cnt = non_upright_cnt2 if best_upright == upright_text2 else non_upright_cnt
                    method: ExtractionMethod = (
                        "pymupdf" if best_upright == upright_text2 else "pdfplumber"
                    )
                    logger.warning("Page %d: both extractors yielded low quality", i + 1)
                    pages_data.append((best_upright, best_raw, cnt, method, None))

        return pages_data, total_pages

    @staticmethod
    def _build_summary(pages: list[PageResult]) -> dict[str, int]:
        """Compute aggregate page counts by extraction outcome."""
        total = len(pages)
        ok = sum(1 for p in pages if not p.low_confidence and not p.needs_review and not p.error)
        ocr = sum(1 for p in pages if p.method == "ocr")
        failed = sum(1 for p in pages if p.method == "failed" or p.error)
        review = sum(1 for p in pages if p.needs_review)

        return {
            "total": total,
            "pages_ok": ok,
            "pages_ocr": ocr,
            "pages_failed": failed,
            "pages_needs_review": review,
        }
