from app.llm import generate_response

answer = generate_response(
    "Explain RAG in one sentence."
)

print(answer)