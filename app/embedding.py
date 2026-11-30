import re
import math
from nltk.stem import PorterStemmer


VOCABULARY = [
    "fastapi",
    "python",
    "api",
    "ollama",
    "model",
    "local",
    "weather",
    "sunny"
]

STOP_WORDS = {
    "a", "an", "the",
    "is", "am", "are", "was", "were",
    "be", "been", "being",
    "and", "or", "but",
    "of", "in", "on", "at", "to",
    "for", "from", "with", "by",
    "as", "it", "this", "that",
    "these", "those"
}

stemmer = PorterStemmer()

class TfidfEmbedder:

    def __init__(self):
        self.vocabulary = {}
        self.idf = {}
        self.is_fitted = False

    def tokenize(self, text: str) -> list[str]:

        if not isinstance(text, str):
            raise TypeError("text must be a string")

        words = re.findall(r"\b\w+\b", text.lower())

        filtered_words = [
            word
            for word in words
            if word not in STOP_WORDS
        ]

        stemmed_words = [
            stemmer.stem(word)
            for word in filtered_words
        ]

        return stemmed_words

    def fit(self, documents: list[str]) -> None:

        if not documents:
            raise ValueError("Documents cannot be empty")

        document_frequency = {}
        total_documents = len(documents)

        for document in documents:

            words = set(self.tokenize(document))

            for word in words:
                document_frequency[word] = (
                    document_frequency.get(word, 0) + 1
                )

        vocabulary_words = sorted(document_frequency)

        self.vocabulary = {
            word: index
            for index, word in enumerate(vocabulary_words)
        }

        self.idf = {
            word: math.log(
                (total_documents + 1) /
                (document_frequency[word] + 1)
            ) + 1
            for word in vocabulary_words
        }

        self.is_fitted = True

    def transform(self, text: str) -> list[float]:

        if not self.is_fitted:
            raise RuntimeError("Embedder must be fitted first")

        words = self.tokenize(text)

        total_words = len(words)

        vector = [0.0] * len(self.vocabulary)

        if total_words == 0:
            return vector

        word_counts = {}

        for word in words:
            if word in self.vocabulary:
                word_counts[word] = (
                    word_counts.get(word, 0) + 1
                )

        for word, count in word_counts.items():

            tf = count / total_words

            tfidf = tf * self.idf[word]

            index = self.vocabulary[word]

            vector[index] = tfidf

        magnitude = math.sqrt(
            sum(value ** 2 for value in vector)
        )

        if magnitude > 0:
            vector = [
                value / magnitude
                for value in vector
            ]

        return vector

    def fit_transform(
        self,
        documents: list[str]
    ) -> list[list[float]]:

        self.fit(documents)

        return [
            self.transform(document)
            for document in documents
        ]


def embed_text(text: str) -> list[float]:

    if not isinstance(text, str):
        raise TypeError("text must be a string")

    words = re.findall(r"\b\w+\b", text.lower())

    vector = []

    for word in VOCABULARY:
        vector.append(float(words.count(word)))

    # Normalize the vector
    magnitude = math.sqrt(
        sum(value ** 2 for value in vector)
    )

    if magnitude > 0:
        vector = [
            value / magnitude
            for value in vector
        ]

    return vector

def embed_documents(texts: list[str]) -> list[list[float]]:

    embeddings = []

    for text in texts:
        vector = embed_text(text)
        embeddings.append(vector)

    return embeddings


def cosine_similarity(
    vector_a: list[float],
    vector_b: list[float]
) -> float:

    if not isinstance(vector_a, list) or not isinstance(vector_b, list):
        raise TypeError("Vectors must be lists")

    if len(vector_a) != len(vector_b):
        raise ValueError("Vectors must have the same dimension")

    for vector in (vector_a, vector_b):
        for value in vector:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ValueError(
                    "Vector values must be finite numbers"
                )

    dot_product = sum(
        a * b
        for a, b in zip(vector_a, vector_b)
    )

    magnitude_a = math.sqrt(
        sum(a ** 2 for a in vector_a)
    )

    magnitude_b = math.sqrt(
        sum(b ** 2 for b in vector_b)
    )

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    similarity = dot_product / (magnitude_a * magnitude_b)

    return max(-1.0, min(1.0, similarity))


def search_similar(
    query: str,
    documents: list[str],
    top_k: int = 3
) -> list[dict]:

    query_vector = embed_text(query)

    document_vectors = embed_documents(documents)

    results = []

    for document, vector in zip(documents, document_vectors):

        score = cosine_similarity(
            query_vector,
            vector
        )

        results.append({
            "document": document,
            "score": score
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:top_k]