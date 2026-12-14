# Chunking configuration
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


def split_text_into_chunks(text: str):
    """
    Divide text into smaller chunks with overlapping content.
    """

    chunks = []

    start = 0
    text_length = len(text)

    while start < text_length:

        end = min(start + CHUNK_SIZE, text_length)

        # Try to avoid splitting words unnecessarily
        if end < text_length:
            split_position = max(
                text.rfind(" ", start, end),
                text.rfind("\n", start, end)
            )

            if split_position > start + (CHUNK_SIZE // 2):
                end = split_position

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        start = end - CHUNK_OVERLAP

    return chunks

def chunk_extracted_pages(extracted_pages: list):
    """
    Split extracted document pages into chunks
    while preserving page numbers.
    """

    all_chunks = []

    for page in extracted_pages:

        page_text = page["text"]
        page_number = page["page_number"]

        page_chunks = split_text_into_chunks(page_text)

        for chunk in page_chunks:
            all_chunks.append({
                "text": chunk,
                "page_number": page_number
            })

    return all_chunks