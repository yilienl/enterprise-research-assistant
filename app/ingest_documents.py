
from pathlib import Path

from app.ingestion import ingest_txt_into_vector_store
from app.vector_store import VectorStore


PROJECT_ROOT = Path(__file__).resolve().parent.parent

SOURCE_FILE = PROJECT_ROOT / "data" / "test_document.txt"
VECTOR_STORE_FILE = PROJECT_ROOT / "data" / "vector_store.pkl"


def main():

    store = VectorStore()

    count = ingest_txt_into_vector_store(
        file_path=str(SOURCE_FILE),
        vector_store=store,
        chunk_size=100,
        overlap=20
    )

    store.save(str(VECTOR_STORE_FILE))

    print("Ingestion completed.")
    print("Imported chunks:", count)
    print("Stored documents:", len(store.documents))
    print("Stored metadata:", store.metadatas)


if __name__ == "__main__":
    main()
