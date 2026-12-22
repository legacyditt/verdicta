"""End-to-end document parsing and AI extraction pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.services.extractor.docx_extractor import DocxExtractor
from app.services.extractor.llm_client import ExtractionResultWithMeta, GeminiExtractor
from app.services.extractor.mapper import MappedFact, map_extraction_to_facts
from app.services.extractor.pdf_extractor import PdfExtractor


@dataclass
class PipelineOutput:
    """Complete output of document parsing, AI extraction, and fact mapping."""

    extraction_meta: ExtractionResultWithMeta
    mapped_facts: list[MappedFact]
    document_summary: dict[str, Any]


def run_extraction_pipeline(
    file_path: str | Path,
    api_key: str | None = None,
    model_name: str | None = None,
) -> PipelineOutput:
    """Parse a PDF or DOCX verdict and extract Article 54(1) KUHP facts.

    Args:
        file_path: Path to the uploaded ``.pdf`` or ``.docx`` file.
        api_key: Optional Gemini API key override.
        model_name: Optional Gemini model name override.

    Returns:
        PipelineOutput: AI extraction metadata, normalized facts, and parser stats.

    Raises:
        FileNotFoundError: If ``file_path`` does not exist.
        ValueError: If the file extension is not ``.pdf`` or ``.docx``.
        GeminiExtractionError: If AI extraction or response parsing fails.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        parsed_doc = PdfExtractor().extract(path).to_dict()
        doc_summary = parsed_doc.get("summary", {})
    elif suffix in {".docx", ".doc"}:
        parsed_doc = DocxExtractor().extract(path).to_dict()
        doc_summary = {
            "method": parsed_doc.get("method"),
            "paragraphs": len(parsed_doc.get("paragraphs", [])),
        }
    else:
        raise ValueError(f"Unsupported file format: {suffix}. Expected .pdf or .docx.")

    extractor = GeminiExtractor(api_key=api_key)
    extraction_meta = extractor.extract(parsed_doc, model_name=model_name)
    mapped_facts = map_extraction_to_facts(extraction_meta.result)

    return PipelineOutput(
        extraction_meta=extraction_meta,
        mapped_facts=mapped_facts,
        document_summary=doc_summary,
    )
