from app.document_loader import load_txt
from app.text_splitter import split_text_by_sentences


def ingest_txt(
    file_path: str,
    chunk_size: int = 500,
    overlap: int = 50
) -> list[str]:

    text = load_txt(file_path)

    chunks = split_text_by_sentences(
        text,
        chunk_size=chunk_size,
        overlap=overlap
    )

    return chunks