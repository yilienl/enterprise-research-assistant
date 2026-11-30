
import pickle
import math

from app.embedding import TfidfEmbedder, cosine_similarity


class VectorStore:

    def __init__(self):
        self.documents = []
        self.embeddings = []
        self.metadatas = []
        self.embedder = TfidfEmbedder()


    def add_documents(
        self,
        documents: list[str],
        metadatas: list[dict] = None
    ):

        if not (
                len(self.documents)
                == len(self.embeddings)
                == len(self.metadatas)
        ):
            raise ValueError(
                "Vector store data is inconsistent"
            )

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

        # Combine existing and new documents
        combined_documents = self.documents + documents
        combined_metadatas = (
            self.metadatas
            + [dict(metadata) for metadata in metadatas]
        )

        # Refit TF-IDF using the complete document collection
        new_embedder = TfidfEmbedder()

        if combined_documents:
            new_embeddings = new_embedder.fit_transform(
                combined_documents
            )
        else:
            new_embeddings = []

        # Update the vector store only after successful embedding
        self.documents = combined_documents
        self.embeddings = new_embeddings
        self.metadatas = combined_metadatas
        self.embedder = new_embedder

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

        if not self.documents:
            return []

        query_vector = self.embedder.transform(query)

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
            "version": 2,
            "embedding_type": "tfidf",
            "documents": self.documents,
            "embeddings": self.embeddings,
            "metadatas": self.metadatas,
            "embedder": {
                "vocabulary": self.embedder.vocabulary,
                "idf": self.embedder.idf,
                "is_fitted": self.embedder.is_fitted
            }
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

        if not isinstance(documents, list):
            raise ValueError("Documents must be a list")

        if not isinstance(embeddings, list):
            raise ValueError("Embeddings must be a list")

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

        metadatas = data.get(
            "metadatas",
            [{} for _ in documents]
        )

        if not isinstance(metadatas, list):
            raise ValueError("Metadatas must be a list")

        if not all(
            isinstance(metadata, dict)
            for metadata in metadatas
        ):
            raise ValueError("Invalid metadata data")

        if not (
            len(documents)
            == len(embeddings)
            == len(metadatas)
        ):
            raise ValueError(
                "Vector store data count mismatch"
            )

        version = data.get("version")

        # Legacy format has no version field.
        # Version 2 is the current TF-IDF format.
        if version not in (None, 2):
            raise ValueError("Unsupported vector store version")

        if version == 2 and data.get("embedding_type") != "tfidf":
            raise ValueError("Unsupported embedding type")

        # New TF-IDF format
        if "embedder" in data:

            embedder_data = data["embedder"]

            if not isinstance(embedder_data, dict):
                raise ValueError("Invalid embedder data")

            vocabulary = embedder_data.get("vocabulary")
            idf = embedder_data.get("idf")
            is_fitted = embedder_data.get("is_fitted")

            if not isinstance(vocabulary, dict):
                raise ValueError("Invalid vocabulary data")

            if not isinstance(idf, dict):
                raise ValueError("Invalid IDF data")

            if not isinstance(is_fitted, bool):
                raise ValueError("Invalid embedder state")

            if set(vocabulary) != set(idf):
                raise ValueError(
                    "Vocabulary and IDF terms mismatch"
                )

            if not all(
                isinstance(index, int)
                and not isinstance(index, bool)
                and 0 <= index < len(vocabulary)
                for index in vocabulary.values()
            ):
                raise ValueError("Invalid vocabulary indices")

            if sorted(vocabulary.values()) != list(
                range(len(vocabulary))
            ):
                raise ValueError("Vocabulary indices are not continuous")

            if not all(
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
                and value > 0
                for value in idf.values()
            ):
                raise ValueError("Invalid IDF values")

            if documents and not is_fitted:
                raise ValueError(
                    "Non-empty vector store must have a fitted embedder"
                )

            if not is_fitted and vocabulary:
                raise ValueError(
                    "Unfitted embedder cannot have a vocabulary"
                )

            expected_dimension = len(vocabulary)

            if not all(
                len(vector) == expected_dimension
                and all(
                    isinstance(value, (int, float))
                    and not isinstance(value, bool)
                    and math.isfinite(value)
                    for value in vector
                )
                for vector in embeddings
            ):
                raise ValueError("Invalid embedding dimensions or values")

            embedder = TfidfEmbedder()
            embedder.vocabulary = vocabulary
            embedder.idf = idf
            embedder.is_fitted = is_fitted

            self.documents = documents
            self.embeddings = embeddings
            self.metadatas = metadatas
            self.embedder = embedder

        else:
            # Legacy format:
            # Rebuild embeddings using the new TF-IDF implementation.
            embedder = TfidfEmbedder()

            if documents:
                rebuilt_embeddings = embedder.fit_transform(
                    documents
                )
            else:
                rebuilt_embeddings = []

            self.documents = documents
            self.embeddings = rebuilt_embeddings
            self.metadatas = metadatas
            self.embedder = embedder
