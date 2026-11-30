
import json
import unittest
from unittest.mock import patch

from app.llm import analyze_source


class TestAnalyzeSource(unittest.TestCase):

    @patch("app.llm.generate_response")
    def test_analyze_source_returns_valid_json(self, mock_generate):
        mock_generate.return_value = json.dumps({
            "summary": "vLLM is an inference engine.",
            "key_findings": [
                "Supports efficient LLM inference."
            ],
            "limitations": [
                "Requires suitable hardware."
            ]
        })

        result = analyze_source(
            title="vLLM Documentation",
            url="https://example.com/vllm",
            snippet="An overview of vLLM inference engine."
        )

        data = json.loads(result)

        self.assertIn("summary", data)
        self.assertIn("key_findings", data)
        self.assertIn("limitations", data)

        mock_generate.assert_called_once()


if __name__ == "__main__":
    unittest.main()
