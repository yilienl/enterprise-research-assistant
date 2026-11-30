from pydantic import BaseModel, Field

from app.llm import generate_response


class ResearchPlan(BaseModel):
    sub_questions: list[str] = Field(min_length=3, max_length=5)
    requires_web_search: bool
    requires_knowledge_base: bool


def create_research_plan(question: str) -> ResearchPlan:

    prompt = f"""
    You are an enterprise research planning assistant.

    Analyze the following research question:
    {question}

    Break it down into 3 to 5 specific research questions.

    Decide whether the research requires:
    - Web search for current or external information.
    - Knowledge base search for internal enterprise information.

    Return a JSON object with exactly these fields:
    {{
        "sub_questions": ["question 1", "question 2", "question 3"],
        "requires_web_search": true,
        "requires_knowledge_base": false
    }}
    """

    raw_response = generate_response(prompt)

    plan = ResearchPlan.model_validate_json(raw_response)

    return plan