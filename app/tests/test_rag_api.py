
from fastapi.testclient import TestClient
from unittest.mock import patch

from app.main import app


def test_rag_api():

    mock_result = {
        "question": "What is FastAPI?",
        "answer": "FastAPI is a Python web framework.",
        "retrieved_documents": [
            {
                "document": "FastAPI is a Python web framework.",
                "score": 1.0
            }
        ]
    }

    with patch(
        "app.main.answer_question",
        return_value=mock_result
    ):
        with TestClient(app) as client:

            response = client.post(
                "/rag/ask",
                json={"question": "What is FastAPI?"}
            )

            print("Status Code:", response.status_code)
            print("Response:", response.json())

            assert response.status_code == 200
            assert response.json()["answer"] == (
                "FastAPI is a Python web framework."
            )


if __name__ == "__main__":
    test_rag_api()
