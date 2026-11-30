
from unittest.mock import patch

from app.planner import create_research_plan


fake = """
{
    "sub_questions": [
        "Question 1",
        "Question 2",
        "Question 3"
    ],
    "requires_web_search": true,
    "requires_knowledge_base": false
}
"""

with patch(
    "app.planner.generate_response",
    return_value=fake
):
    plan = create_research_plan(
        "Compare vLLM and SGLang"
    )

    print(plan.model_dump())
