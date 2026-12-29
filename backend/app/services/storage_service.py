"""File storage abstraction for uploaded court decision documents."""

from pathlib import Path
from uuid import uuid4

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc"}


class StorageService:
    """Manages safe local filesystem storage for uploaded court rulings.

    Isolates disk I/O behind a dedicated service so storage can later migrate
    to object storage (S3/MinIO) without modifying routers or business services.
    """

    def __init__(self, base_dir: str | Path) -> None:
        self._base_dir = Path(base_dir).resolve()
        self._base_dir.mkdir(parents=True, exist_ok=True)

    def save_document(self, original_filename: str, content: bytes) -> tuple[str, str]:
        """Validate extension and persist uploaded document bytes under a UUID filename.

        Args:
            original_filename: Original filename sent by the client.
            content: Raw binary bytes of the uploaded document.

        Returns:
            tuple[str, str]: Pair of ``(file_format, relative_storage_path)``
            where ``file_format`` excludes the leading dot (e.g., ``"pdf"``).

        Raises:
            ValueError: If the file extension is not in ``ALLOWED_EXTENSIONS``
                or the uploaded content is empty.
        """
        if not content:
            raise ValueError("Uploaded file is empty.")

        ext = Path(original_filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
            raise ValueError(f"Unsupported file format '{ext}'. Allowed: {allowed}.")

        # Generate a UUID name to prevent collisions and path traversal attacks.
        stored_name = f"{uuid4().hex}{ext}"
        target_path = (self._base_dir / stored_name).resolve()

        # Defensive check guaranteeing the resolved path stays inside base_dir.
        if target_path.parent != self._base_dir:
            raise ValueError("Invalid target storage path.")

        target_path.write_bytes(content)
        return ext.lstrip("."), stored_name

    def resolve_path(self, stored_path: str) -> Path:
        """Resolve a stored relative filename into a verified absolute path.

        Args:
            stored_path: Relative filename stored in ``tbl_dokumen_putusan.file_path``.

        Returns:
            Path: Verified absolute path inside ``base_dir``.

        Raises:
            ValueError: If ``stored_path`` attempts to escape ``base_dir``.
        """
        candidate = (self._base_dir / stored_path).resolve()
        if candidate.parent != self._base_dir:
            raise ValueError("Invalid stored file path.")
        return candidate

    def delete_document(self, stored_path: str) -> None:
        """Delete a stored document if it exists without failing on missing files.

        Args:
            stored_path: Relative filename stored in ``tbl_dokumen_putusan.file_path``.
        """
        target = self.resolve_path(stored_path)
        target.unlink(missing_ok=True)