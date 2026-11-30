
from pathlib import Path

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


def ingest_txt_with_metadata(
    file_path: str,
    chunk_size: int = 500,
    overlap: int = 50
) -> list[dict]:

    chunks = ingest_txt(
        file_path,
        chunk_size=chunk_size,
        overlap=overlap
    )

    source = Path(file_path).name

    results = []

    for index, chunk in enumerate(chunks):

        results.append({
            "document": chunk,
            "metadata": {
                "source": source,
                "chunk_index": index
            }
        })

    return results

def ingest_txt_into_vector_store(
    file_path: str,
    vector_store,
    chunk_size: int = 500,
    overlap: int = 50
) -> int:

    records = ingest_txt_with_metadata(
        file_path,
        chunk_size=chunk_size,
        overlap=overlap
    )

    documents = [
        record["document"]
        for record in records
    ]

    metadatas = [
        record["metadata"]
        for record in records
    ]

    vector_store.add_documents(
        documents,
        metadatas
    )

    return len(records)