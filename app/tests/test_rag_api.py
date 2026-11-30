from fastapi.testclient import TestClient
from unittest.mock import patch, Mock
import unittest
from app.rag import answer_question
from app.main import app


class TestRAGAPI(unittest.TestCase):

    def test_rag_api(self):
        mock_result = {
            "question": "What is FastAPI?",
            "answer": "FastAPI is a Python web framework.",
            "retrieved_documents": [
                {
                    "document": "FastAPI is a Python web framework.",
                    "score": 1.0,
                    "metadata": {
                        "source": "test_document.txt",
                        "chunk_index": 0
                    }
                }
            ],
            "sources": [
                {
                    "source_id": 1,
                    "source": "test_document.txt",
                    "chunk_indices": [0],
                    "scores": [1.0]
                }
            ],
            "grounding_results": [
                {
                    "claim": "FastAPI is a Python web framework.",
                    "source_id": 1,
                    "grounded": True,
                    "overlap_score": 1.0,
                    "reason": "Sufficient word overlap"
                }
            ]
        }

        with patch(
            "app.main.answer_question",
            return_value=mock_result
        ):
            with patch("app.main.init_db"):
                with TestClient(app) as client:

                    response = client.post(
                        "/rag/ask",
                        json={"question": "What is FastAPI?"}
                    )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(
            data["answer"],
            "FastAPI is a Python web framework."
        )

        self.assertEqual(
            data["retrieved_documents"][0]["metadata"]["source"],
            "test_document.txt"
        )

        self.assertEqual(
            data["retrieved_documents"][0]["metadata"]["chunk_index"],
            0
        )

        self.assertEqual(
            data["sources"][0]["source"],
            "test_document.txt"
        )

        self.assertEqual(
            data["sources"][0]["chunk_indices"],
            [0]
        )

        self.assertEqual(
            data["grounding_results"][0]["claim"],
            "FastAPI is a Python web framework."
        )

        self.assertTrue(
            data["grounding_results"][0]["grounded"]
        )

        self.assertEqual(
            data["grounding_results"][0]["overlap_score"],
            1.0
        )

        print("Status Code:", response.status_code)
        print("Response:", data)

    def test_rag_api_with_real_vector_store(self):
        from pathlib import Path
        from app.vector_store import VectorStore

        project_root = Path(__file__).resolve().parents[2]

        vector_store_path = (
                project_root / "data" / "vector_store.pkl"
        )

        store = VectorStore()
        store.load(str(vector_store_path))

        mock_result = {
            "question": "What is FastAPI?",
            "answer": "FastAPI is a Python web framework.",
            "retrieved_documents": store.search(
                "What is FastAPI?",
                top_k=3
            ),
            "sources": [
                {
                    "source_id": 1,
                    "source": "test_document.txt",
                    "chunk_indices": [0],
                    "scores": [1.0]
                }
            ]
        }

        with patch(
                "app.main.answer_question",
                return_value=mock_result
        ):
            with patch("app.main.init_db"):
                with TestClient(app) as client:
                    response = client.post(
                        "/rag/ask",
                        json={"question": "What is FastAPI?"}
                    )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertGreater(
            len(data["retrieved_documents"]),
            0
        )

        self.assertEqual(
            data["retrieved_documents"][0]["metadata"]["source"],
            "test_document.txt"
        )

        print("Status Code:", response.status_code)
        print("Retrieved:", len(data["retrieved_documents"]))
        print("First document:", data["retrieved_documents"][0])


    def test_answer_question_grounding(self):
        from app.vector_store import VectorStore

        store = VectorStore()

        store.add_documents(
            documents=[
                "FastAPI is a Python web framework."
            ],
            metadatas=[
                {
                    "source": "test_document.txt",
                    "chunk_index": 0
                }
            ]
        )

        mock_llm = Mock(
            return_value=(
                "FastAPI is a Python web framework. [Source 1]"
            )
        )

        result = answer_question(
            question="What is FastAPI?",
            vector_store=store,
            top_k=3,
            llm_func=mock_llm
        )

        # Verify that the LLM was called.
        mock_llm.assert_called_once()

        # Verify that the retrieved document exists.
        self.assertGreater(
            len(result["retrieved_documents"]),
            0
        )

        # Verify that citation grounding was executed.
        self.assertEqual(
            len(result["grounding_results"]),
            1
        )

        grounding = result["grounding_results"][0]

        self.assertTrue(grounding["grounded"])

        self.assertEqual(
            grounding["source_id"],
            1
        )

        self.assertEqual(
            grounding["overlap_score"],
            1.0
        )

        print("Answer:", result["answer"])
        print("Grounding Results:", result["grounding_results"])



    def test_answer_question_detects_ungrounded_claim(self):
        from app.vector_store import VectorStore

        store = VectorStore()

        store.add_documents(
            documents=[
                "FastAPI is a Python web framework."
            ],
            metadatas=[
                {
                    "source": "test_document.txt",
                    "chunk_index": 0
                }
            ]
        )

        mock_llm = Mock(
            return_value=(
                "FastAPI is a database management system. [Source 1]"
            )
        )

        result = answer_question(
            question="What is FastAPI?",
            vector_store=store,
            top_k=3,
            llm_func=mock_llm
        )

        self.assertEqual(
            len(result["grounding_results"]),
            1
        )

        grounding = result["grounding_results"][0]

        self.assertFalse(grounding["grounded"])

        self.assertEqual(
            grounding["reason"],
            "Insufficient word overlap"
        )

        print("Grounding Results:", result["grounding_results"])



    def test_rag_api_end_to_end(self):
        from unittest.mock import patch

        with patch("app.main.init_db"):
            with patch(
                    "app.llm.generate_response",
                    return_value="FastAPI is a Python web framework."
            ) as mock_llm:
                with TestClient(app) as client:
                    response = client.post(
                        "/rag/ask",
                        json={"question": "What is FastAPI?"}
                    )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(
            data["answer"],
            "FastAPI is a Python web framework."
        )

        self.assertGreater(
            len(data["retrieved_documents"]),
            0
        )

        first_document = data["retrieved_documents"][0]

        self.assertEqual(
            first_document["metadata"]["source"],
            "test_document.txt"
        )

        self.assertEqual(
            first_document["metadata"]["chunk_index"],
            0
        )

        # Verify that the real RAG pipeline passed
        # the generated context to the LLM.
        mock_llm.assert_called_once()

        prompt = mock_llm.call_args.args[0]

        self.assertIn("test_document.txt", prompt)
        self.assertIn("FastAPI", prompt)

        print("Status Code:", response.status_code)
        print("Answer:", data["answer"])
        print("Retrieved:", len(data["retrieved_documents"]))
        print("Metadata:", first_document["metadata"])
        print("LLM called:", mock_llm.called)


if __name__ == "__main__":
    unittest.main()
