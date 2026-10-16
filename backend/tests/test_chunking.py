from app.ingestion.chunking import split_into_chunks


def test_short_text_is_not_split():
    text = "A short paragraph that fits easily."
    result = split_into_chunks(text, "text", max_chars=1000, overlap_chars=150)
    assert result == [text]


def test_empty_text_returns_no_chunks():
    assert split_into_chunks("   ", "text", max_chars=1000, overlap_chars=150) == []


def test_long_prose_is_split_into_multiple_overlapping_chunks():
    words = [f"word{i}" for i in range(500)]
    text = " ".join(words)
    result = split_into_chunks(text, "text", max_chars=200, overlap_chars=40)

    assert len(result) > 1
    # every chunk must respect the size ceiling
    assert all(len(c) <= 220 for c in result)  # small slack for the boundary word
    # consecutive chunks should share some trailing/leading words (overlap)
    first_words = set(result[0].split())
    second_words = set(result[1].split())
    assert first_words & second_words


def test_table_modality_never_splits_a_row():
    rows = [f"col_a_{i} | col_b_{i} | col_c_{i}" for i in range(50)]
    text = "\n".join(rows)
    result = split_into_chunks(text, "table", max_chars=200, overlap_chars=0)

    assert len(result) > 1
    # every original row must appear as a whole line in exactly the
    # chunk(s) that contain it — never truncated mid-string. Checking
    # exact line membership (not substring) avoids false matches like
    # "col_a_1" being a substring of "col_a_10".
    all_chunk_lines = [line for chunk in result for line in chunk.split("\n")]
    assert all_chunk_lines == rows


def test_spreadsheet_modality_uses_line_splitting_too():
    rows = [f"row {i}" for i in range(100)]
    text = "\n".join(rows)
    result = split_into_chunks(text, "spreadsheet", max_chars=50, overlap_chars=0)
    assert len(result) > 1
    all_chunk_lines = [line for chunk in result for line in chunk.split("\n")]
    assert all_chunk_lines == rows
