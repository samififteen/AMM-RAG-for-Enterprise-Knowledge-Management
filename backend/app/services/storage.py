"""
Upload storage.

Two safety properties this enforces:
  1. The on-disk filename is always a generated UUID + validated extension
     — the user's original filename is stored only as a DB column for
     display, never used to build a filesystem path. This is what rules
     out path traversal (`../../etc/passwd`) and collisions.
  2. Size is enforced while streaming, not just by trusting the
     Content-Length header (which a client can omit or lie about) — we
     stop and delete the partial file the moment the real byte count
     exceeds the configured limit.
"""
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import get_settings

settings = get_settings()

_CHUNK_SIZE = 1024 * 1024  # 1 MB


class FileTooLargeError(Exception):
    def __init__(self, max_size_mb: int):
        self.max_size_mb = max_size_mb
        super().__init__(f"File exceeds the {max_size_mb}MB limit.")


def _storage_root() -> Path:
    root = Path(settings.STORAGE_DIR)
    root.mkdir(parents=True, exist_ok=True)
    return root


async def save_upload(file: UploadFile, extension: str) -> tuple[str, int, bytes]:
    """
    Streams `file` to disk under a generated name.

    Returns (storage_path, size_bytes, header_bytes) — `header_bytes` is
    the first chunk, handed back so the caller can run the magic-byte
    check without re-reading the file.
    """
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    generated_name = f"{uuid.uuid4().hex}{extension}"
    destination = _storage_root() / generated_name

    total = 0
    header_bytes = b""
    with open(destination, "wb") as out:
        first_chunk = True
        while chunk := await file.read(_CHUNK_SIZE):
            total += len(chunk)
            if first_chunk:
                header_bytes = chunk[:16]
                first_chunk = False
            if total > max_bytes:
                out.close()
                destination.unlink(missing_ok=True)
                raise FileTooLargeError(settings.MAX_UPLOAD_SIZE_MB)
            out.write(chunk)

    return str(destination), total, header_bytes


def delete_file(storage_path: str) -> None:
    Path(storage_path).unlink(missing_ok=True)
