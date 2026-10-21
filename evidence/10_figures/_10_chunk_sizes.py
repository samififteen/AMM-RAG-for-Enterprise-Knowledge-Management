"""
10_figures/_10_chunk_sizes.py — Figure 5 data source.

CMD (cwd backend): .venv/Scripts/python.exe ../evidence/10_figures/_10_chunk_sizes.py
(run from backend/ so get_settings() picks up backend/.env)
Requires: Postgres up (docker, host port 5433).

Reads EVERY chunk's real character length from document_chunks (the live
database the API serves from) and writes:
    evidence/10_figures/10b_chunk_sizes.json

The size limit and overlap are read from app.core.config (CHUNK_MAX_CHARS /
CHUNK_OVERLAP_CHARS) so the figure's limit line is the configured value,
not a typed-in guess.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "backend"))

from sqlalchemy import func, select  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.database.session import SessionLocal  # noqa: E402
from app.models.document import Document, DocumentChunk  # noqa: E402

OUT = pathlib.Path(__file__).parent / "10b_chunk_sizes.json"
settings = get_settings()
db = SessionLocal()

rows = db.execute(
    select(DocumentChunk.content, Document.file_name)
    .join(Document, Document.id == DocumentChunk.document_id)
    .order_by(DocumentChunk.created_at, DocumentChunk.sequence_index)
).all()
db.close()

sizes = [len(content) for content, _ in rows]
per_doc: dict[str, int] = {}
for _, fname in rows:
    per_doc[fname] = per_doc.get(fname, 0) + 1

payload = {
    "cmd": "(cwd backend) .venv/Scripts/python.exe ../evidence/10_figures/_10_chunk_sizes.py",
    "source": "SELECT length(content) FROM document_chunks JOIN documents ... (live DB)",
    "chunk_max_chars_config": settings.CHUNK_MAX_CHARS,
    "chunk_overlap_chars_config": settings.CHUNK_OVERLAP_CHARS,
    "total_chunks": len(sizes),
    "min_chars": min(sizes),
    "max_chars": max(sizes),
    "avg_chars": round(sum(sizes) / len(sizes), 1),
    "chunks_over_limit": sum(1 for s in sizes if s > settings.CHUNK_MAX_CHARS),
    "chunks_by_document": per_doc,
    "sizes": sizes,
}
OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
print(json.dumps({k: v for k, v in payload.items() if k != "sizes"}, indent=2))
print(f"written: {OUT}")
