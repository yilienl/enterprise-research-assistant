import unittest

from app.ingestion import ingest_txt


class TestIngestion(unittest.TestCase):

    def test_ingest_txt(self):

        chunks = ingest_txt(
            "data/test_document.txt",
            chunk_size=100,
            overlap=20
        )

        self.assertGreater(len(chunks), 0)

        for chunk in chunks:
            self.assertLessEqual(len(chunk), 100)
            self.assertIsInstance(chunk, str)


if __name__ == "__main__":
    unittest.main()