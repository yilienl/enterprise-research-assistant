
from app.vector_store import VectorStore
from app.rag import answer_question


store = VectorStore()

store.add_documents(
    [
        "Enterprise Research Assistant This project uses FastAPI to build an AI research assistant."
    ],
    [
        {
            "source": "test_document.txt",
            "chunk_index": 0
        }
    ]
)


def mock_llm(prompt: str) -> str:
    return "FastAPI is a Python web framework."


result = answer_question(
    "What is FastAPI?",
    store,
    top_k=2,
    llm_func=mock_llm
)


print("Question:", result["question"])
print("Retrieved:", len(result["retrieved_documents"]))
print("Answer:", result["answer"])
print("Retrieved documents:", result["retrieved_documents"])
print("Context:", result["context"])
