
import unittest
from pathlib import Path

from app.vector_store import VectorStore


class TestVectorStorePersistence(unittest.TestCase):

    def test_vector_store_persistence(self):

        project_root = Path(__file__).resolve().parents[2]

        file_path = (
            project_root
            / "data"
            / "vector_store.pkl"
        )

        store = VectorStore()
        store.load(str(file_path))

        print("Documents:", len(store.documents))
        print("Embeddings:", len(store.embeddings))
        print("Metadata:", store.metadatas)

        self.assertEqual(len(store.documents), 4)
        self.assertEqual(len(store.embeddings), 4)
        self.assertEqual(len(store.metadatas), 4)

        self.assertEqual(
            store.metadatas[0]["source"],
            "test_document.txt"
        )

        self.assertEqual(
            store.metadatas[0]["chunk_index"],
            0
        )


if __name__ == "__main__":
    unittest.main()
