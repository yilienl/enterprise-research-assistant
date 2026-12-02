import json
from app.llm import generate_response


def evaluate_evidence(sub_question: str, context: str) -> dict:

    # Step 1: Handle empty RAG context
    if not context or not context.strip():
        return {
            "sufficient": False,
            "needs_web_search": True,
            "reason": "No relevant internal documents were retrieved."
        }

    # Step 2: Build the evaluation prompt
    prompt = f"""
    You are an enterprise research evidence evaluator.

    Evaluate whether the following internal evidence
    is sufficient to answer the research question.

    Research Question:
    {sub_question}

    Internal Evidence:
    {context}

    Evaluation rules:
    1. Determine whether the evidence directly answers the question.
    2. Consider whether important information is missing.
    3. If the question requires current or external information
       that the internal evidence cannot provide,
       web search is needed.
    4. Do not assume that evidence is sufficient
       just because documents were retrieved.

    Return a JSON object with exactly these fields:
    {{
        "sufficient": true,
        "needs_web_search": false,
        "reason": "Explain your evaluation."
    }}
    """

    # Step 3: Ask the LLM to evaluate the evidence
    raw_response = generate_response(
        prompt,
        output_format="json"
    )

    # Step 4: Parse the JSON response
    result = json.loads(raw_response)

    # Step 5: Validate the evaluation result
    if not isinstance(result.get("sufficient"), bool):
        raise ValueError("Invalid sufficient value.")

    if not isinstance(result.get("needs_web_search"), bool):
        raise ValueError("Invalid needs_web_search value.")

    if not isinstance(result.get("reason"), str):
        raise ValueError("Invalid reason value.")

    return result
