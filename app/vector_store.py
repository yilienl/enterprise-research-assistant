
from app.embedding import embed_documents, embed_text, cosine_similarity
import pickle

class VectorStore:

    def __init__(self):
        self.documents = []
        self.embeddings = []

    def add_documents(self, documents: list[str]):

        if not isinstance(documents, list):
            raise TypeError("documents must be a list")

        if not all(
                isinstance(document, str) and document.strip()
                for document in documents
        ):
            raise ValueError(
                "All documents must be non-empty strings"
            )

        vectors = embed_documents(documents)

        if len(documents) != len(vectors):
            raise ValueError(
                "Documents and embeddings count mismatch"
            )

        self.documents.extend(documents)
        self.embeddings.extend(vectors)

    def search(self, query: str, top_k: int = 3) -> list[dict]:

        if not isinstance(top_k, int) or isinstance(top_k, bool):
            raise TypeError("top_k must be an integer")

        if top_k <= 0:
            raise ValueError("top_k must be positive")

        if len(self.documents) != len(self.embeddings):
            raise ValueError(
                "Documents and embeddings are inconsistent"
            )

        query_vector = embed_text(query)

        results = []

        for document, vector in zip(
                self.documents,
                self.embeddings
        ):
            score = cosine_similarity(query_vector, vector)

            if score > 0:
                results.append({
                    "document": document,
                    "score": score
                })

        results.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        return results[:top_k]

    def save(self, file_path: str):

        if len(self.documents) != len(self.embeddings):
            raise ValueError(
                "Documents and embeddings are inconsistent"
            )

        data = {
            "documents": self.documents,
            "embeddings": self.embeddings
        }

        with open(file_path, "wb") as file:
            pickle.dump(data, file)

    def load(self, file_path: str):

        with open(file_path, "rb") as file:
            data = pickle.load(file)

        if not isinstance(data, dict):
            raise ValueError("Invalid vector store format")

        if "documents" not in data or "embeddings" not in data:
            raise ValueError("Missing required vector store fields")

        documents = data["documents"]
        embeddings = data["embeddings"]

        if not isinstance(documents, list):
            raise ValueError("Documents must be a list")

        if not isinstance(embeddings, list):
            raise ValueError("Embeddings must be a list")

        if len(documents) != len(embeddings):
            raise ValueError("Documents and embeddings count mismatch")

        if not all(isinstance(doc, str) for doc in documents):
            raise ValueError("Invalid document data")

        if not all(isinstance(vector, list) for vector in embeddings):
            raise ValueError("Invalid embedding data")

        self.documents = documents
        self.embeddings = embeddings
