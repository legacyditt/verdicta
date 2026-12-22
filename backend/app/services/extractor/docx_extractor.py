"""DOCX text extractor with paragraph/table support and watermark cleaning."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.services.extractor.watermark_cleaner import clean_pages

logger = logging.getLogger(__name__)


@dataclass
class DocxParagraph:
    """Single paragraph extracted from a DOCX document."""

    index: int
    text: str
    raw_text: str
    style: str | None = None


@dataclass
class DocxExtractionResult:
    """Full extraction result for a DOCX document."""

    source_file: str
    extractor_version: str
    paragraphs: list[DocxParagraph]
    full_text: str
    raw_full_text: str
    method: str
    watermark_patterns_detected: list[str] = field(default_factory=list)
    removed_watermark_lines: list[str] = field(default_factory=list)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize the extraction result into a plain dictionary."""
        return {
            "source_file": self.source_file,
            "extractor_version": self.extractor_version,
            "method": self.method,
            "full_text": self.full_text,
            "raw_full_text": self.raw_full_text,
            "paragraphs": [
                {
                    "index": p.index,
                    "text": p.text,
                    "raw_text": p.raw_text,
                    "style": p.style,
                }
                for p in self.paragraphs
            ],
            "watermark_patterns_detected": self.watermark_patterns_detected,
            "removed_watermark_lines": self.removed_watermark_lines,
            "error": self.error,
        }


class DocxExtractor:
    """Extract and clean text from DOCX court decision documents."""

    VERSION = "1.0.0"

    def __init__(
        self,
        use_mammoth: bool = False,
        watermark_threshold: float = 0.40,
        include_tables: bool = True,
    ) -> None:
        """Initialize the DOCX extractor.

        Args:
            use_mammoth: Whether to use mammoth instead of python-docx.
            watermark_threshold: Frequency threshold passed to watermark cleaning.
            include_tables: Whether to include table cell text in python-docx mode.
        """
        self.use_mammoth = use_mammoth
        self.watermark_threshold = watermark_threshold
        self.include_tables = include_tables

    def extract(self, docx_path: str | Path) -> DocxExtractionResult:
        """Extract and clean text from a DOCX file.

        Args:
            docx_path: Path to the DOCX file.

        Returns:
            DocxExtractionResult: Cleaned paragraphs and full document text.

        Raises:
            FileNotFoundError: If ``docx_path`` does not exist.
            ValueError: If ``docx_path`` is not a ``.docx`` or ``.doc`` file.
        """
        docx_path = Path(docx_path)
        if not docx_path.exists():
            raise FileNotFoundError(f"File not found: {docx_path}")
        if docx_path.suffix.lower() not in {".docx", ".doc"}:
            raise ValueError(f"Not a DOCX file: {docx_path}")

        logger.info("Extracting DOCX: %s", docx_path.name)

        if self.use_mammoth:
            return self._extract_mammoth(docx_path)
        return self._extract_python_docx(docx_path)

    def _extract_python_docx(self, docx_path: Path) -> DocxExtractionResult:
        """Extract paragraphs and tables using python-docx."""
        from docx import Document

        try:
            doc = Document(str(docx_path))
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to open DOCX: %s", exc)
            return DocxExtractionResult(
                source_file=str(docx_path),
                extractor_version=self.VERSION,
                paragraphs=[],
                full_text="",
                raw_full_text="",
                method="python-docx",
                error=str(exc),
            )

        raw_paragraphs: list[tuple[str, str | None]] = []
        for para in doc.paragraphs:
            text = para.text.strip()
            style = para.style.name if para.style else None
            raw_paragraphs.append((text, style))

        if self.include_tables:
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(
                        cell.text.strip() for cell in row.cells if cell.text.strip()
                    )
                    if row_text:
                        raw_paragraphs.append((row_text, "Table"))

        return self._build_result(docx_path, raw_paragraphs, method="python-docx")

    def _extract_mammoth(self, docx_path: Path) -> DocxExtractionResult:
        """Extract text using mammoth when installed."""
        try:
            import mammoth
        except ImportError as exc:
            raise ImportError("mammoth is not installed. Run: pip install mammoth") from exc

        try:
            with open(docx_path, "rb") as fh:
                result = mammoth.extract_raw_text(fh)
            raw_text = result.value
        except Exception as exc:  # noqa: BLE001
            logger.error("mammoth extraction failed: %s", exc)
            return DocxExtractionResult(
                source_file=str(docx_path),
                extractor_version=self.VERSION,
                paragraphs=[],
                full_text="",
                raw_full_text="",
                method="mammoth",
                error=str(exc),
            )

        raw_paragraphs = [
            (block.strip(), None)
            for block in raw_text.split("\n\n")
            if block.strip()
        ]
        return self._build_result(docx_path, raw_paragraphs, method="mammoth")

    def _build_result(
        self,
        docx_path: Path,
        raw_paragraphs: list[tuple[str, str | None]],
        method: str,
    ) -> DocxExtractionResult:
        """Run watermark cleaning across paragraphs and assemble the result."""
        para_texts = [text for text, _ in raw_paragraphs]
        clean_result = clean_pages(para_texts, threshold=self.watermark_threshold)

        cleaned_paragraphs: list[DocxParagraph] = []
        all_removed: list[str] = []
        wm_patterns = list(clean_result.watermark_candidates) + clean_result.regex_matches

        for idx, ((raw_text, style), cr) in enumerate(
            zip(raw_paragraphs, clean_result.page_results)
        ):
            cleaned_paragraphs.append(
                DocxParagraph(
                    index=idx,
                    text=cr.cleaned_text,
                    raw_text=raw_text,
                    style=style,
                )
            )
            all_removed.extend(cr.removed_lines)

        full_clean = "\n\n".join(p.text for p in cleaned_paragraphs if p.text.strip())
        full_raw = "\n\n".join(t for t, _ in raw_paragraphs if t.strip())

        return DocxExtractionResult(
            source_file=str(docx_path),
            extractor_version=self.VERSION,
            paragraphs=cleaned_paragraphs,
            full_text=full_clean,
            raw_full_text=full_raw,
            method=method,
            watermark_patterns_detected=list(dict.fromkeys(wm_patterns)),
            removed_watermark_lines=list(dict.fromkeys(all_removed)),
        )
