"""
Chunk splitting.

Phase 4 already produces structure-aware units (one PDF page, one DOCX
paragraph, one PPTX slide, one XLSX sheet...). Some of those are too big
for a good retrieval chunk (a dense PDF page can be thousands of
characters) — this module applies a size ceiling on top, without
undoing the structural boundaries: an oversized unit is split into
several overlapping pieces, never merged across unit boundaries.

Table/spreadsheet content is split on whole lines only (never mid-row) —
character-count sliding windows are fine for prose but would corrupt a
rendered table row.
"""
_TABLE_MODALITIES = {"table", "spreadsheet"}


def _split_by_lines(text: str, max_chars: int) -> list[str]:
    lines = text.split("\n")
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for line in lines:
        line_len = len(line) + 1
        if current and current_len + line_len > max_chars:
            chunks.append("\n".join(current))
            current, current_len = [], 0
        current.append(line)
        current_len += line_len

    if current:
        chunks.append("\n".join(current))
    return chunks


def _split_by_words(text: str, max_chars: int, overlap_chars: int) -> list[str]:
    words = text.split()
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for word in words:
        word_len = len(word) + 1
        if current and current_len + word_len > max_chars:
            chunks.append(" ".join(current))

            # Carry trailing words worth ~overlap_chars into the next
            # chunk so context isn't lost at the boundary.
            overlap: list[str] = []
            overlap_len = 0
            for w in reversed(current):
                if overlap_len + len(w) + 1 > overlap_chars:
                    break
                overlap.insert(0, w)
                overlap_len += len(w) + 1
            current, current_len = overlap, overlap_len

        current.append(word)
        current_len += word_len

    if current:
        chunks.append(" ".join(current))
    return chunks


def split_into_chunks(text: str, modality: str, max_chars: int, overlap_chars: int) -> list[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= max_chars:
        return [text]

    if modality in _TABLE_MODALITIES:
        return _split_by_lines(text, max_chars)
    return _split_by_words(text, max_chars, overlap_chars)
