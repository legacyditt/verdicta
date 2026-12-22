"""Optional OCR fallback for scanned PDF pages using pytesseract."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_DPI = 300
LOW_CONFIDENCE_THRESHOLD = 60.0
DEFAULT_LANG = "ind+eng"


@dataclass
class OcrPageResult:
    """OCR extraction output for a single PDF page."""

    page: int
    text: str
    confidence: float
    low_confidence: bool
    needs_review: bool
    error: str | None = None


def _configure_tesseract() -> None:
    """Point pytesseract to TESSERACT_CMD when provided in the environment."""
    try:
        import pytesseract

        custom_cmd = os.environ.get("TESSERACT_CMD")
        if custom_cmd:
            pytesseract.pytesseract.tesseract_cmd = custom_cmd
            logger.debug("Tesseract cmd set to: %s", custom_cmd)
    except ImportError:
        pass


class OcrFallback:
    """Render PDF pages to images and extract text via pytesseract."""

    def __init__(
        self,
        lang: str = DEFAULT_LANG,
        dpi: int = DEFAULT_DPI,
        low_confidence_threshold: float = LOW_CONFIDENCE_THRESHOLD,
    ) -> None:
        """Initialize the OCR fallback runner.

        Args:
            lang: Tesseract language code string (e.g., ``"ind+eng"``).
            dpi: Rendering resolution for PDF-to-image conversion.
            low_confidence_threshold: Mean confidence below which pages require review.
        """
        self.lang = lang
        self.dpi = dpi
        self.low_confidence_threshold = low_confidence_threshold
        _configure_tesseract()

    def extract_pages(
        self,
        pdf_path: str | Path,
        page_numbers: list[int] | None = None,
    ) -> list[OcrPageResult]:
        """Run OCR on selected pages of a PDF file.

        Args:
            pdf_path: Path to the PDF file.
            page_numbers: Optional 1-indexed page numbers to process. None processes all pages.

        Returns:
            list[OcrPageResult]: OCR results ordered by page number.

        Raises:
            FileNotFoundError: If ``pdf_path`` does not exist.
            ImportError: If ``pytesseract`` is not installed.
            RuntimeError: If PDF pages cannot be rendered into images.
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"File not found: {pdf_path}")

        try:
            import pytesseract
        except ImportError as exc:
            raise ImportError(
                "pytesseract is not installed. Install with: pip install -e '.[ocr]'"
            ) from exc

        logger.info("OCR: converting %s at %d DPI", pdf_path.name, self.dpi)
        images = self._render_pages(pdf_path, page_numbers)
        return [self._ocr_image(img, page_num, pytesseract) for page_num, img in images]

    def extract_single_page(
        self,
        pdf_path: str | Path,
        page_number: int,
    ) -> OcrPageResult:
        """Run OCR on a single 1-indexed PDF page.

        Args:
            pdf_path: Path to the PDF file.
            page_number: 1-indexed page number.

        Returns:
            OcrPageResult: OCR output for the requested page.
        """
        results = self.extract_pages(pdf_path, page_numbers=[page_number])
        if not results:
            return OcrPageResult(
                page=page_number,
                text="",
                confidence=-1.0,
                low_confidence=True,
                needs_review=True,
                error="No OCR output returned.",
            )
        return results[0]

    def _render_pages(
        self,
        pdf_path: Path,
        page_numbers: list[int] | None,
    ) -> list[tuple[int, Any]]:
        """Render target PDF pages into PIL images, preferring PyMuPDF to avoid Poppler."""
        images: list[tuple[int, Any]] = []
        try:
            import pymupdf
            from PIL import Image

            with pymupdf.open(str(pdf_path)) as doc:
                total_doc_pages = len(doc)
                target_pages = (
                    page_numbers if page_numbers else list(range(1, total_doc_pages + 1))
                )
                for page_num in target_pages:
                    if 1 <= page_num <= total_doc_pages:
                        page = doc[page_num - 1]
                        pix = page.get_pixmap(dpi=self.dpi)
                        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                        images.append((page_num, img))
            return images
        except Exception as exc:  # noqa: BLE001
            logger.warning("PyMuPDF rendering failed, falling back to pdf2image: %s", exc)

        try:
            from pdf2image import convert_from_path

            first = min(page_numbers) if page_numbers else 1
            last = max(page_numbers) if page_numbers else None
            raw_imgs = convert_from_path(
                str(pdf_path),
                dpi=self.dpi,
                first_page=first,
                last_page=last,
            )
            page_nums = list(range(first, first + len(raw_imgs)))
            return [
                (p, img)
                for p, img in zip(page_nums, raw_imgs)
                if not page_numbers or p in page_numbers
            ]
        except Exception as exc:
            raise RuntimeError(f"Failed to render PDF pages to images: {exc}") from exc

    def _ocr_image(self, image: Any, page_num: int, pytesseract: Any) -> OcrPageResult:
        """Execute pytesseract OCR on a PIL image and calculate mean confidence."""
        try:
            data = pytesseract.image_to_data(
                image,
                lang=self.lang,
                output_type=pytesseract.Output.DICT,
            )
            text = pytesseract.image_to_string(image, lang=self.lang)

            confidences = [
                c for c in data.get("conf", []) if isinstance(c, (int, float)) and c >= 0
            ]
            mean_conf = sum(confidences) / len(confidences) if confidences else -1.0
            low_conf = mean_conf < self.low_confidence_threshold if mean_conf >= 0 else True
            needs_review = low_conf or len(text.strip()) < 10

            return OcrPageResult(
                page=page_num,
                text=text,
                confidence=mean_conf,
                low_confidence=low_conf,
                needs_review=needs_review,
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("OCR failed for page %d: %s", page_num, exc)
            return OcrPageResult(
                page=page_num,
                text="",
                confidence=-1.0,
                low_confidence=True,
                needs_review=True,
                error=str(exc),
            )
