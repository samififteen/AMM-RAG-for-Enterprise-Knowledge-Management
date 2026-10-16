"""
Upload-time validation.

Two independent checks, deliberately kept separate:
  1. Extension allow-list — cheap, rejects obviously wrong file types
     before any bytes are read.
  2. Magic-byte sniff — a file renamed from .exe to .pdf still won't have
     the PDF header, so extension checking alone isn't enough (spec
     section 18: "file validation", "allowed MIME types").

Neither replaces real content parsing (Phase 4) — this only answers
"is this plausibly the file type it claims to be", not "is it well-formed".
"""
from dataclasses import dataclass

from app.core.config import get_settings

settings = get_settings()


class UnsupportedFileTypeError(Exception):
    def __init__(self, extension: str):
        self.extension = extension
        super().__init__(f"Unsupported file extension: {extension or '(none)'}")


class ContentMismatchError(Exception):
    def __init__(self, extension: str):
        self.extension = extension
        super().__init__(
            f"File content does not match its .{extension.lstrip('.')} extension."
        )


@dataclass
class MagicSignature:
    offset: int
    signatures: tuple[bytes, ...]


# OOXML formats (.docx/.pptx/.xlsx) are all ZIP containers, so they share
# a signature — a real content-type distinction would require opening the
# zip and checking `[Content_Types].xml`, which is Phase 4's job.
_ZIP_SIGNATURE = MagicSignature(0, (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"))

MAGIC_SIGNATURES: dict[str, MagicSignature] = {
    ".pdf": MagicSignature(0, (b"%PDF-",)),
    ".docx": _ZIP_SIGNATURE,
    ".pptx": _ZIP_SIGNATURE,
    ".xlsx": _ZIP_SIGNATURE,
    ".png": MagicSignature(0, (b"\x89PNG\r\n\x1a\n",)),
    ".jpg": MagicSignature(0, (b"\xff\xd8\xff",)),
    ".jpeg": MagicSignature(0, (b"\xff\xd8\xff",)),
    # .txt / .md are free-form text — no reliable magic bytes to check.
}


def get_extension(file_name: str) -> str:
    if "." not in file_name:
        return ""
    return "." + file_name.rsplit(".", 1)[-1].lower()


def validate_extension(file_name: str) -> str:
    ext = get_extension(file_name)
    if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
        raise UnsupportedFileTypeError(ext)
    return ext


def validate_content_matches_extension(header_bytes: bytes, extension: str) -> None:
    """
    `header_bytes` should be at least the first 16 bytes of the file.
    No-ops for extensions with no reliable signature (.txt, .md).
    """
    signature = MAGIC_SIGNATURES.get(extension)
    if signature is None:
        return
    window = header_bytes[signature.offset: signature.offset + 8]
    if not any(window.startswith(sig) for sig in signature.signatures):
        raise ContentMismatchError(extension)
