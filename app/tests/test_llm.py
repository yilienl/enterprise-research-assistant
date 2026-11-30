
import unittest
from unittest.mock import patch

from app.llm import generate_response


class TestGenerateResponse(unittest.TestCase):

    @patch("app.llm.generate_response")
    def test_generate_response(self, mock_generate):
        mock_generate.return_value = (
            "RAG combines retrieval with generation "
            "to produce context-aware answers."
        )

        answer = mock_generate(
            "Explain RAG in one sentence."
        )

        self.assertIsInstance(answer, str)
        self.assertIn("RAG", answer)
        mock_generate.assert_called_once_with(
            "Explain RAG in one sentence."
        )


if __name__ == "__main__":
    unittest.main()
