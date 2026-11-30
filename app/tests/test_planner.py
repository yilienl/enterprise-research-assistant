
import unittest
from unittest.mock import patch

from app.planner import create_research_plan


class TestCreateResearchPlan(unittest.TestCase):

    @patch("app.planner.generate_response")
    def test_create_research_plan(self, mock_generate):
        mock_generate.return_value = """
        {
            "sub_questions": [
                "What is vLLM?",
                "What is SGLang?",
                "How do their architectures differ?"
            ],
            "requires_web_search": true,
            "requires_knowledge_base": false
        }
        """

        plan = create_research_plan(
            "Compare vLLM and SGLang"
        )

        self.assertEqual(len(plan.sub_questions), 3)
        self.assertTrue(plan.requires_web_search)
        self.assertFalse(plan.requires_knowledge_base)

        mock_generate.assert_called_once()


if __name__ == "__main__":
    unittest.main()
