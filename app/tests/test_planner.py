from app.planner import create_research_plan


plan = create_research_plan(
    "Compare vLLM and SGLang"
)

print("Research Plan:")
print(plan)

print("\nSub Questions:")
for question in plan.sub_questions:
    print("-", question)

print("\nWeb Search:", plan.requires_web_search)
print("Knowledge Base:", plan.requires_knowledge_base)