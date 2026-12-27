from src.ingest import chunk_by_paragraph

def test_basic_split():
    text = "First paragraph here with enough length to pass the minimum threshold easily.\n\nSecond paragraph also long enough to count as its own chunk on its own merit."
    chunks = chunk_by_paragraph(text, min_len=50)
    assert len(chunks) == 2
    assert chunks[0][0].startswith("First paragraph")
    assert chunks[1][0].startswith("Second paragraph")

def test_short_paragraphs_merge():
    text = "Short one.\n\nShort two.\n\nShort three, still under the limit combined maybe not."
    chunks = chunk_by_paragraph(text, min_len=50)
    # short paragraphs should be merged into fewer, longer chunks
    assert all(len(c[0]) >= 50 or c == chunks[-1] for c in chunks)

def test_offsets_point_to_real_text():
    text = "Alpha paragraph content goes here for testing purposes today.\n\nBeta paragraph content also goes here for the same reason."
    chunks = chunk_by_paragraph(text, min_len=30)
    for chunk_text, start, end in chunks:
        assert text[start:end] == chunk_text  # this is the core guarantee


def test_merged_paragraphs_preserve_offsets():
    text = "  One.\n  \nTwo.\n\nThree.  "
    assert chunk_by_paragraph(text) == [(text.strip(), 2, len(text) - 2)]
