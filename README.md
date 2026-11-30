# Enterprise Research Assistant

An AI-powered enterprise research assistant built with Python and FastAPI.

The system combines background research task processing with a Retrieval-Augmented Generation (RAG) pipeline to retrieve relevant knowledge and generate context-based answers.

## Features

### Research Task Management
- FastAPI-based REST API
- Research task creation and status management
- Background task processing
- Task recovery and retry mechanisms
- LLM provider abstraction

### Retrieval-Augmented Generation (RAG)
- TXT document loading
- Sentence-aware text chunking with overlap
- From-scratch, vocabulary-based text embeddings
- Cosine similarity for vector comparison
- In-memory vector search
- Vector store persistence using Pickle
- Context construction and prompt generation
- LLM-based answer generation
- Basic prompt injection defenses
- Graceful handling of empty retrieval results

## System Architecture

```text
                User
                  |
                  v
             FastAPI API
                  |
          +-------+-------+
          |               |
          v               v
    Research Tasks     RAG Pipeline
          |               |
          v               v
    Task Planner      Document Retrieval
          |               |
          v               v
   Background Worker  Vector Store
                          |
                          v
                    Text Embeddings
                          |
                          v
                    Retrieved Context
                          |
                          v
                     LLM Provider
                          |
                          v
                     Final Answer
```

## RAG Data Pipeline

```text
TXT Documents
      |
      v
Document Loader
      |
      v
Text Splitter
      |
      v
Embedding Generation
      |
      v
Vector Store
      |
      v
Similarity Search
      |
      v
Context Construction
      |
      v
Prompt Construction
      |
      v
LLM Answer Generation
```

## Technology Stack

- Python
- FastAPI
- Pydantic
- Ollama / OpenAI provider integration
- NumPy-free, from-scratch embedding and cosine similarity implementation
- Pickle for vector store persistence
- Pytest / unittest.mock for testing

## Project Structure

```text
enterprise-research-assistant/
│
├── app/
│   ├── main.py
│   ├── database.py
│   ├── planner.py
│   ├── worker.py
│   ├── recovery.py
│   ├── source_manager.py
│   ├── llm.py
│   │
│   ├── document_loader.py
│   ├── text_splitter.py
│   ├── ingestion.py
│   ├── embedding.py
│   ├── vector_store.py
│   ├── rag.py
│   │
│   └── tests/
│       ├── __init__.py
│       ├── test_analyze_source.py
│       ├── test_cancellation.py
│       ├── test_cancel_check.py
│       ├── test_concurrent_workers.py
│       ├── test_database.py
│       ├── test_failover.py
│       ├── test_ingestion.py
│       ├── test_llm.py
│       ├── test_multi_worker.py
│       ├── test_multi_worker_cancellation.py
│       ├── test_planner.py
│       ├── test_planner_provider.py
│       ├── test_rag_api.py
│       ├── test_rag_mock.py
│       ├── test_source_dedup.py
│       ├── test_source_manager.py
│       ├── test_text_splitter.py
│       ├── test_worker.py
│       ├── test_worker_cancellation.py
│       └── test_worker_llm.py
│
├── data/
│   ├── test_document.txt
│   └── vector_store.pkl
│
├── requirements.txt
├── README.md
└── .gitignore
```

## Running the Project

Install dependencies:

```powershell
pip install -r requirements.txt
```

Run the FastAPI application:

```powershell
uvicorn app.main:app --reload
```

Open the interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

The RAG endpoint is:

```text
POST /rag/ask
```

Example request:

```json
{
    "question": "What is FastAPI?"
}
```

## Testing

The project includes tests for research task management, background workers, LLM providers, document ingestion, and RAG functionality.

Run the RAG mock test:

```powershell
.\venv\Scripts\python.exe -m app.tests.test_rag_mock
```

Run the FastAPI RAG integration test:

```powershell
.\venv\Scripts\python.exe -m app.tests.test_rag_api
```

Tests use mocked LLM responses where appropriate, avoiding unnecessary real LLM inference during testing.

Test files are organized under `app/tests/`.


## Current Limitations

- The current embedding implementation uses a predefined vocabulary rather than a pretrained semantic embedding model.
- Retrieval quality is limited by the vocabulary and cannot reliably capture semantic similarity.
- Vector search currently uses in-memory computation rather than a dedicated vector database.
- Pickle files should only be loaded from trusted sources.
- Prompt injection defenses are basic and do not guarantee complete protection.

## Future Improvements

- Integrate pretrained embedding models.
- Add a production-grade vector database such as FAISS or Chroma.
- Implement advanced retrieval and reranking.
- Improve document ingestion and support additional file formats.
- Add more comprehensive API validation and monitoring.
- Improve production deployment and security.
