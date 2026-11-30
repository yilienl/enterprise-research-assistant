import unittest

from app.text_splitter import (
    split_text,
    split_text_by_sentences,
    split_long_sentence
)


class TestTextSplitter(unittest.TestCase):

    def test_chunk_size_limit(self):

        text = "A" * 1000

        chunks = split_text(
            text,
            chunk_size=100,
            overlap=20
        )

        for chunk in chunks:
            self.assertLessEqual(len(chunk), 100)

    def test_sentence_boundary(self):

        text = (
            "Sentence A is about FastAPI. "
            "Sentence B is about enterprise research. "
            "Sentence C is about retrieval systems."
        )

        chunks = split_text_by_sentences(
            text,
            chunk_size=75,
            overlap=0
        )

        for chunk in chunks:
            self.assertLessEqual(len(chunk), 75)

        self.assertIn(
            "Sentence A is about FastAPI.",
            chunks[0]
        )

    def test_word_boundary(self):

        sentence = "The cat is sleeping on the comfortable sofa."

        chunks = split_long_sentence(
            sentence,
            chunk_size=20,
            overlap=0
        )

        self.assertTrue(
            all(len(chunk) <= 20 for chunk in chunks)
        )

        self.assertEqual(
            " ".join(chunks),
            sentence
        )

    def test_word_overlap(self):

        sentence = "The cat is sleeping on the comfortable sofa."

        chunks = split_long_sentence(
            sentence,
            chunk_size=20,
            overlap=5
        )

        for i in range(len(chunks) - 1):

            previous_words = set(chunks[i].split())
            next_words = set(chunks[i + 1].split())

            shared_words = previous_words & next_words

            self.assertTrue(
                shared_words,
                f"No overlap between chunk {i} and {i + 1}"
            )

    def test_long_word_character_split(self):

        sentence = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

        chunks = split_long_sentence(
            sentence,
            chunk_size=10,
            overlap=0
        )

        self.assertTrue(
            all(len(chunk) <= 10 for chunk in chunks)
        )

        self.assertEqual(
            "".join(chunks),
            sentence
        )

    def test_mixed_sentence_and_long_sentence(self):

        text = (
            "FastAPI builds APIs. "
            "The cat is sleeping on the comfortable sofa near the large window "
            "while the sunlight enters the room and illuminates the entire space. "
            "RAG retrieves knowledge."
        )

        chunks = split_text_by_sentences(
            text,
            chunk_size=50,
            overlap=10
        )

        # 確認所有 Chunk 都符合長度限制
        for chunk in chunks:
            self.assertLessEqual(len(chunk), 50)

        # 確認所有原始單字都有保留
        original_words = text.split()

        chunk_words = [
            word
            for chunk in chunks
            for word in chunk.split()
        ]

        for word in original_words:
            self.assertIn(word, chunk_words)

        # 確認一般短句仍然存在
        self.assertTrue(
            any("FastAPI builds APIs." in chunk for chunk in chunks)
        )

        self.assertTrue(
            any("RAG retrieves knowledge." in chunk for chunk in chunks)
        )

    def test_invalid_chunk_size(self):

        with self.assertRaises(ValueError):
            split_text(
                "Hello world",
                chunk_size=0
            )

    def test_negative_overlap(self):

        with self.assertRaises(ValueError):
            split_text(
                "Hello world",
                chunk_size=100,
                overlap=-1
            )

    def test_overlap_equal_to_chunk_size(self):

        with self.assertRaises(ValueError):
            split_text(
                "Hello world",
                chunk_size=100,
                overlap=100
            )

    def test_invalid_text_type(self):

        with self.assertRaises(TypeError):
            split_text(
                123,
                chunk_size=100,
                overlap=10
            )

    def test_long_word_followed_by_another_word(self):

        sentence = "1234567890123456789 abcde"

        chunks = split_long_sentence(
            sentence,
            chunk_size=20,
            overlap=5
        )

        self.assertTrue(len(chunks) > 1)

        for chunk in chunks:
            self.assertLessEqual(len(chunk), 20)

        self.assertIn("abcde", " ".join(chunks))

    def test_invalid_long_sentence_chunk_size_type(self):

        with self.assertRaises(TypeError):
            split_long_sentence(
                "Hello world",
                chunk_size=10.5,
                overlap=2
            )

    def test_invalid_long_sentence_overlap(self):

        with self.assertRaises(ValueError):
            split_long_sentence(
                "Hello world",
                chunk_size=20,
                overlap=-1
            )

    def test_invalid_sentence_chunk_size_type(self):

        with self.assertRaises(TypeError):
            split_text_by_sentences(
                "Hello world.",
                chunk_size=10.5,
                overlap=2
            )

if __name__ == "__main__":
    unittest.main()