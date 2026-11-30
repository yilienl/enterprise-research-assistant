from app.ingestion import ingest_txt_into_vector_store
from app.vector_store import VectorStore

vector_store = VectorStore()

count = ingest_txt_into_vector_store(
    "data/test_document.txt",
    vector_store,
    chunk_size=100,
    overlap=20
)


print("Imported chunks:", count)
print("Stored documents:", len(vector_store.documents))
print("Stored metadata:", vector_store.metadatas)

results = vector_store.search(
    "FastAPI Python",
    top_k=3
)

for result in results:
    print("Document:", result["document"])
    print("Score:", result["score"])
    print("Metadata:", result["metadata"])
    print()