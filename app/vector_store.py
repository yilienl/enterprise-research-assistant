
import pickle

from app.embedding import (
    embed_documents,
    embed_text,
    cosine_similarity
)


class VectorStore:

    def __init__(self):
        self.documents = []
        self.embeddings = []
        self.metadatas = []

    def add_documents(
        self,
        documents: list[str],
        metadatas: list[dict] = None
    ):

        if not isinstance(documents, list):
            raise TypeError("documents must be a list")

        if not all(
            isinstance(document, str) and document.strip()
            for document in documents
        ):
            raise ValueError(
                "All documents must be non-empty strings"
            )

        if metadatas is None:
            metadatas = [{} for _ in documents]

        if not isinstance(metadatas, list):
            raise TypeError("metadatas must be a list")

        if len(documents) != len(metadatas):
            raise ValueError(
                "Documents and metadatas count mismatch"
            )

        if not all(
            isinstance(metadata, dict)
            for metadata in metadatas
        ):
            raise ValueError(
                "All metadata entries must be dictionaries"
            )

        vectors = embed_documents(documents)

        if len(documents) != len(vectors):
            raise ValueError(
                "Documents and embeddings count mismatch"
            )

        self.documents.extend(documents)
        self.embeddings.extend(vectors)
        self.metadatas.extend(
            dict(metadata) for metadata in metadatas
        )

    def search(
        self,
        query: str,
        top_k: int = 3
    ) -> list[dict]:

        if not isinstance(top_k, int) or isinstance(top_k, bool):
            raise TypeError("top_k must be an integer")

        if top_k <= 0:
            raise ValueError("top_k must be positive")

        if not (
            len(self.documents)
            == len(self.embeddings)
            == len(self.metadatas)
        ):
            raise ValueError(
                "Vector store data is inconsistent"
            )

        query_vector = embed_text(query)

        results = []

        for document, vector, metadata in zip(
            self.documents,
            self.embeddings,
            self.metadatas
        ):

            score = cosine_similarity(
                query_vector,
                vector
            )

            if score > 0:
                results.append({
                    "document": document,
                    "score": score,
                    "metadata": metadata
                })

        results.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        return results[:top_k]

    def save(self, file_path: str):

        if not (
            len(self.documents)
            == len(self.embeddings)
            == len(self.metadatas)
        ):
            raise ValueError(
                "Vector store data is inconsistent"
            )

        data = {
            "documents": self.documents,
            "embeddings": self.embeddings,
            "metadatas": self.metadatas
        }

        with open(file_path, "wb") as file:
            pickle.dump(data, file)

    def load(self, file_path: str):

        with open(file_path, "rb") as file:
            data = pickle.load(file)

        if not isinstance(data, dict):
            raise ValueError(
                "Invalid vector store format"
            )

        if (
            "documents" not in data
            or "embeddings" not in data
        ):
            raise ValueError(
                "Missing required vector store fields"
            )

        documents = data["documents"]
        embeddings = data["embeddings"]

        # Backward compatibility with the old format
        metadatas = data.get(
            "metadatas",
            [{} for _ in documents]
            if isinstance(documents, list)
            else None
        )

        if not isinstance(documents, list):
            raise ValueError("Documents must be a list")

        if not isinstance(embeddings, list):
            raise ValueError("Embeddings must be a list")

        if not isinstance(metadatas, list):
            raise ValueError("Metadatas must be a list")

        if not (
            len(documents)
            == len(embeddings)
            == len(metadatas)
        ):
            raise ValueError(
                "Vector store data count mismatch"
            )

        if not all(
            isinstance(doc, str)
            for doc in documents
        ):
            raise ValueError("Invalid document data")

        if not all(
            isinstance(vector, list)
            for vector in embeddings
        ):
            raise ValueError("Invalid embedding data")

        if not all(
            isinstance(metadata, dict)
            for metadata in metadatas
        ):
            raise ValueError("Invalid metadata data")

        self.documents = documents
        self.embeddings = embeddings
        self.metadatas = metadatas
