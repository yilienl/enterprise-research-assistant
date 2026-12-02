import uuid

from app.planner import ResearchPlan
from app.database import add_source

def build_search_queries(plan: ResearchPlan) -> list[str]:
    if not plan.requires_web_search:
        return []

    queries = []

    for question in plan.sub_questions:
        queries.append(question)

    return queries




def save_search_results(task_id: str, results: list[dict]):

    for result in results:

        source_id = str(uuid.uuid4())

        add_source(
            task_id=task_id,
            source_id=source_id,
            url=result["url"],
            title=result["title"],
            snippet=result["snippet"],
            content=result.get("content", "")
        )