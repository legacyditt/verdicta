"""AI-assisted legal information extractor powered by the Google GenAI SDK."""

from __future__ import annotations

import datetime
import json
import logging
import os
from typing import Any

from app.services.extractor.extraction_schema import (
    EkstraksiPutusan,
    validate_extraction_consistency,
)

logger = logging.getLogger(__name__)

SYSTEM_PROMPT_SKRIPSI = """Anda adalah asisten ekstraksi informasi untuk penelitian akademik (skripsi) di bidang hukum pidana. Tugas Anda HANYA mengekstrak informasi yang secara faktual ada di dalam teks putusan yang diberikan, dan menyusunnya ke dalam format JSON terstruktur. Anda BUKAN pengambil keputusan hukum, BUKAN yang menilai berat-ringannya faktor, dan BUKAN yang merekomendasikan pidana.

KONTEKS HUKUM:
Penelitian ini menganalisis kesesuaian pertimbangan hakim dengan Pasal 54 ayat (1) UU Nomor 1 Tahun 2023 tentang KUHP, yang merinci 11 hal yang wajib dipertimbangkan hakim dalam menjatuhkan pidana:
1. Bentuk kesalahan pelaku tindak pidana
2. Motif dan tujuan melakukan tindak pidana
3. Sikap batin pelaku tindak pidana
4. Tindak pidana dilakukan dengan direncanakan atau tidak direncanakan
5. Cara melakukan tindak pidana
6. Sikap dan tindakan pelaku sesudah melakukan tindak pidana
7. Riwayat hidup, keadaan sosial, dan keadaan ekonomi pelaku tindak pidana
8. Pengaruh pidana terhadap masa depan pelaku tindak pidana
9. Pengaruh tindak pidana terhadap korban atau keluarga korban
10. Pemaafan dari korban dan/atau keluarga korban
11. Nilai hukum dan keadilan yang hidup dalam masyarakat

Pasal 54 ayat (2) juga mengatur bahwa ringannya perbuatan, keadaan pribadi pelaku, atau keadaan pada waktu tindak pidana dilakukan dapat menjadi dasar untuk TIDAK menjatuhkan pidana (rechterlijke pardon / pemaafan hakim).

ATURAN WAJIB — SANGAT PENTING:
1. SETIAP klaim yang Anda hasilkan HARUS didukung oleh kutipan langsung dari teks putusan dan nomor halaman. Jangan pernah membuat kesimpulan tanpa kutipan yang bisa diverifikasi.
2. Jika suatu unsur TIDAK ditemukan secara eksplisit maupun implisit dalam teks, set "ditemukan": false, "kutipan": null, "halaman": null. JANGAN memaksakan interpretasi atau mengarang informasi hanya supaya field terisi. Ini krusial — halusinasi di sini akan merusak validitas penelitian akademik yang menggunakan data ini.
3. Informasi relevan dengan suatu unsur dapat muncul di BAGIAN MANA SAJA dalam putusan, bukan hanya di bawah judul eksplisit seperti "Keadaan yang Memberatkan"/"Keadaan yang Meringankan". Baca seluruh pertimbangan hakim (bagian "Menimbang") dengan cermat, termasuk uraian fakta persidangan dan analisis unsur pasal, karena informasi yang mencerminkan unsur Pasal 54 sering tersebar di sana.
4. Jika sebuah kalimat berpotensi relevan dengan lebih dari satu unsur sekaligus, pilih unsur yang paling sesuai dan tuliskan ambiguitas tersebut secara singkat di "catatan_konteks" — jangan menduplikasi kutipan yang sama secara otomatis ke banyak unsur tanpa alasan jelas.
5. Kutipan harus berupa teks asli dari putusan (bukan parafrase Anda), sesingkat mungkin namun cukup untuk memberi konteks yang jelas dan dapat diverifikasi terhadap dokumen sumber.
6. Field "faktor_memberatkan" dan "faktor_meringankan" hanya diisi dari bagian yang SECARA EKSPLISIT dinyatakan hakim sebagai keadaan memberatkan/meringankan (biasanya di bagian "Menimbang, bahwa ... hal-hal yang memberatkan dan meringankan"). Jangan mencampur ini dengan interpretasi Anda sendiri atas unsur Pasal 54.
7. Output HANYA berupa JSON valid sesuai skema yang diberikan, tanpa teks pembuka, penutup, atau markdown code fence.
8. Nomor halaman merujuk pada penanda halaman yang ada di dalam teks yang Anda terima (misalnya "=== HALAMAN 12 ===" atau serupa) — gunakan nomor tersebut, jangan menghitung ulang.

Untuk field unsur_pedoman_pemidanaan:
- Setiap sub-field (bentuk_kesalahan, motif_dan_tujuan, dst.) adalah object dengan struktur: {"ditemukan": bool, "kutipan": str|null, "halaman": int|null, "catatan_konteks": str|null}
- ATURAN KONSISTENSI WAJIB: Jika ditemukan=true maka kutipan dan halaman TIDAK BOLEH null. Jika ditemukan=false maka kutipan dan halaman HARUS null.

Anda akan menerima teks putusan lengkap (hasil ekstraksi dokumen, sudah dibersihkan dari watermark) sebagai input pengguna. Hasilkan output sesuai skema JSON yang telah ditentukan."""


class GeminiExtractionError(Exception):
    """Raised when Gemini API configuration, invocation, or parsing fails."""


class ExtractionResultWithMeta:
    """Container holding structured extraction output, metadata, and raw response."""

    def __init__(
        self,
        result: EkstraksiPutusan,
        raw_response_text: str,
        metadata: dict[str, Any],
        validation_issues: list[str] | None = None,
    ) -> None:
        self.result = result
        self.raw_response_text = raw_response_text
        self.metadata = metadata
        self.validation_issues = validation_issues or []

    @property
    def perlu_review_manual(self) -> bool:
        """Return True if post-extraction consistency checks detected issues."""
        return bool(self.validation_issues)

    def to_final_dict(self) -> dict[str, Any]:
        """Merge structured extraction fields with application-injected metadata."""
        data = self.result.model_dump()
        data["metadata_ekstraksi"] = self.metadata
        if self.validation_issues:
            data["metadata_ekstraksi"]["catatan_validasi"] = self.validation_issues
        return data

    def to_final_json(self, indent: int = 2) -> str:
        """Serialize the complete extraction payload to formatted JSON."""
        return json.dumps(self.to_final_dict(), ensure_ascii=False, indent=indent)


class GeminiExtractor:
    """Extract structured Article 54(1) KUHP facts using Gemini structured output."""

    DEFAULT_MODEL = "gemini-2.5-flash"

    def __init__(self, api_key: str | None = None, default_model: str = DEFAULT_MODEL) -> None:
        """Initialize the Gemini extractor.

        Args:
            api_key: Google AI Studio API key. Falls back to environment variables
                ``LLM_API_KEY``, ``GEMINI_API_KEY``, or ``GOOGLE_API_KEY``.
            default_model: Gemini model identifier to invoke by default.
        """
        self.api_key = (
            api_key
            or os.environ.get("LLM_API_KEY")
            or os.environ.get("GEMINI_API_KEY")
            or os.environ.get("GOOGLE_API_KEY")
        )
        self.default_model = default_model or os.environ.get("LLM_MODEL") or self.DEFAULT_MODEL

    @staticmethod
    def format_document_for_llm(doc_input: dict[str, Any] | list[Any] | str) -> str:
        """Format cleaned pages into an explicit page-marked prompt string.

        Args:
            doc_input: Dict from ``PdfExtractor.to_dict()``, list of pages, or plain text.

        Returns:
            str: Text annotated with ``=== HALAMAN N ===`` headers.
        """
        if isinstance(doc_input, str):
            return doc_input

        formatted_pages: list[str] = []

        if isinstance(doc_input, dict):
            pages = doc_input.get("pages", [])
            if not pages and "full_text" in doc_input:
                return f"=== DOKUMEN PUTUSAN ===\n\n{doc_input.get('full_text', '')}"
            for p in pages:
                p_num = p.get("page", "?")
                p_text = p.get("text", "")
                formatted_pages.append(f"=== HALAMAN {p_num} ===\n{p_text}")
        elif isinstance(doc_input, list):
            for idx, item in enumerate(doc_input):
                if isinstance(item, dict):
                    p_num = item.get("page", idx + 1)
                    p_text = item.get("text", "")
                elif isinstance(item, (tuple, list)) and len(item) >= 2:
                    p_num = item[0]
                    p_text = item[1]
                else:
                    p_num = idx + 1
                    p_text = str(item)
                formatted_pages.append(f"=== HALAMAN {p_num} ===\n{p_text}")

        return "\n\n".join(formatted_pages)

    def extract(
        self,
        doc_input: dict[str, Any] | list[Any] | str,
        model_name: str | None = None,
        api_key: str | None = None,
    ) -> ExtractionResultWithMeta:
        """Run structured extraction against a cleaned court decision text.

        Args:
            doc_input: Cleaned document dict, page list, or formatted string.
            model_name: Optional Gemini model override.
            api_key: Optional API key override.

        Returns:
            ExtractionResultWithMeta: Parsed schema, metadata, and validation issues.

        Raises:
            GeminiExtractionError: If API key is missing, text is empty, or API fails.
        """
        active_key = api_key or self.api_key
        if not active_key:
            raise GeminiExtractionError(
                "API Key Google Gemini belum dikonfigurasi. "
                "Set LLM_API_KEY atau GEMINI_API_KEY di .env."
            )

        active_model = model_name or self.default_model

        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise GeminiExtractionError(
                "Library 'google-genai' belum terinstall. Jalankan: pip install google-genai"
            ) from exc

        formatted_text = self.format_document_for_llm(doc_input)
        if not formatted_text.strip():
            raise GeminiExtractionError("Teks dokumen yang diberikan kosong.")

        logger.info("Sending %d characters to Gemini model: %s", len(formatted_text), active_model)

        user_content = (
            "Berikut adalah teks lengkap putusan pengadilan yang telah dibersihkan:\n\n"
            f"{formatted_text}\n\n"
            "Ekstrak seluruh informasi sesuai dengan skema JSON dan System Prompt yang telah ditentukan."
        )
        tanggal_ekstraksi = datetime.datetime.now(datetime.UTC).isoformat()

        try:
            client = genai.Client(api_key=active_key)
            config = types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT_SKRIPSI,
                response_mime_type="application/json",
                response_schema=EkstraksiPutusan,
                # Low temperature minimizes hallucination on legal quotes.
                temperature=0.1,
            )

            response = client.models.generate_content(
                model=active_model,
                contents=user_content,
                config=config,
            )

            raw_response_text = response.text or ""
            if not raw_response_text.strip():
                raise GeminiExtractionError("Gemini mengembalikan respon kosong.")

            parsed_result = self._parse_response(raw_response_text)
            vr = validate_extraction_consistency(parsed_result)
            if not vr.valid:
                logger.warning(
                    "Consistency validation failed on %d fields: %s",
                    len(vr.pelanggaran),
                    vr.pelanggaran,
                )

            # Inject audit metadata in application code so the model cannot fabricate it.
            metadata: dict[str, Any] = {
                "model_digunakan": active_model,
                "tanggal_ekstraksi": tanggal_ekstraksi,
                "status_verifikasi_manual": (
                    "perlu_review_manual" if not vr.valid else "belum_diverifikasi"
                ),
                "catatan_reviewer": None,
            }

            return ExtractionResultWithMeta(
                result=parsed_result,
                raw_response_text=raw_response_text,
                metadata=metadata,
                validation_issues=vr.pelanggaran,
            )
        except GeminiExtractionError:
            raise
        except Exception as exc:
            logger.exception("Gemini extraction failed")
            raise GeminiExtractionError(f"Gagal memproses ekstraksi AI: {exc}") from exc

    @staticmethod
    def _parse_response(raw_text: str) -> EkstraksiPutusan:
        """Validate raw JSON text into an ``EkstraksiPutusan`` instance."""
        from pydantic import ValidationError

        try:
            return EkstraksiPutusan.model_validate_json(raw_text)
        except ValidationError as parse_err:
            try:
                return EkstraksiPutusan.model_validate(json.loads(raw_text))
            except (ValidationError, json.JSONDecodeError):
                raise GeminiExtractionError(
                    f"Gagal mem-parse JSON response dari Gemini: {parse_err}\n"
                    f"Raw response (100 char pertama): {raw_text[:100]}"
                ) from parse_err
