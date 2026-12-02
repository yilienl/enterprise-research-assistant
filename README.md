# Enterprise Research Assistant

An LLM-powered enterprise research assistant built with Python and FastAPI.

The system integrates Retrieval-Augmented Generation (RAG), evidence evaluation, conditional external search, background source processing, and report synthesis into an end-to-end research workflow.

It combines internal knowledge retrieval with external source analysis to generate structured, context-grounded research reports.

## Features

### 1. LLM-Powered Research Planning
- Decompose user questions into 3–5 research sub-questions.
- Generate structured research plans using an LLM.
- Support interchangeable Ollama and OpenAI providers through an LLM provider abstraction.
- Persist research plans and task states in SQLite.

### 2. Retrieval-Augmented Generation (RAG)
- Load and process TXT documents.
- Sentence-aware text chunking with overlap.
- From-scratch TF-IDF text embedding implementation.
- Stop-word removal and Porter stemming.
- Cosine similarity for document retrieval.
- Persistent vector store using Pickle.
- Context construction and LLM-based answer generation.
- Source attribution and basic citation grounding.
- Basic prompt injection defenses.
- Graceful handling of empty retrieval results.

### 3. Evidence Evaluation & Conditional Search
- Evaluate retrieved internal evidence for each research sub-question.
- Use an LLM to determine whether external search is needed.
- Route research tasks through conditional search logic.
- Skip external search when internal evidence is considered sufficient.

### 4. External Source Management
- Integrate a pluggable Search Provider interface.
- Include a MockSearchProvider for controlled search-result simulation.
- Normalize and deduplicate external sources.
- Persist external sources and processing states in SQLite.

### 5. Reliable Background Worker Processing
- Process pending external sources asynchronously.
- Atomic source claiming using SQLite transactions.
- Lease-based task ownership.
- Heartbeat-based lease renewal.
- Fencing tokens to prevent stale workers from completing claimed sources.
- Task cancellation and recovery mechanisms.
- Source analysis using an LLM provider.

### 6. Research Report Synthesis
- Combine internal RAG evidence and completed external source analyses.
- Generate a consolidated research report using an LLM.
- Persist intermediate research evidence and final results.
- Track task lifecycle states, including running, completed, cancelled, and failed.

## System Architecture

The system consists of the following major components:

- **API Layer:** FastAPI endpoints for research task creation, status retrieval, and RAG queries.
- **Planning Layer:** Planner decomposes user questions into research sub-questions.
- **Orchestration Layer:** Research Workflow coordinates retrieval, evidence evaluation, conditional search, source processing, and report synthesis.
- **RAG Layer:** Retrieves relevant internal knowledge using a TF-IDF-based vector store.
- **Evidence Evaluation Layer:** Uses an LLM to assess whether retrieved evidence is sufficient.
- **External Research Layer:** Search Provider and Source Manager handle external search results.
- **Worker Layer:** Processes external sources with lease-based coordination and recovery mechanisms.
- **LLM Provider Layer:** Provides a unified interface for Ollama and OpenAI model calls.
- **Persistence Layer:** SQLite stores research tasks, plans, sources, and processing results.

## Research Workflow

1. User submits a research question through `POST /research`.
2. FastAPI creates a research task and invokes the Planner.
3. The Planner uses an LLM to generate research sub-questions.
4. The Research Workflow processes each sub-question:
   - Retrieve relevant internal documents through RAG.
   - Evaluate retrieved evidence using the Evidence Evaluator.
   - Use the LLM evaluation result to determine whether external search is required.
   - If required, retrieve search results and pass them to the Source Manager.
5. Save external sources and intermediate research evidence.
6. The Worker processes pending external sources and generates source analyses.
7. The Report Synthesizer combines internal evidence and completed external analyses.
8. Save the final report and update the task status.
9. The user retrieves the completed result through `GET /research/{task_id}`.

## Technology Stack

- Python 3.10
- FastAPI
- Pydantic
- SQLite
- Ollama / OpenAI
- TF-IDF (from-scratch implementation)
- NLTK Porter Stemmer
- Pickle
- Cosine Similarity
- unittest / unittest.mock

## Project Structure

```text
enterprise-research-assistant/
│
├── app/
│   ├── main.py
│   ├── database.py
│   ├── planner.py
│   ├── llm.py
│   ├── rag.py
│   ├── evidence_evaluator.py
│   ├── search_provider.py
│   ├── source_manager.py
│   ├── worker.py
│   ├── report_synthesizer.py
│   ├── recovery.py
│   │
│   ├── document_loader.py
│   ├── text_splitter.py
│   ├── ingestion.py
│   ├── ingest_documents.py
│   ├── embedding.py
│   ├── vector_store.py
│   │
│   └── tests/
│
├── data/
│   ├── test_document.txt
│   └── vector_store.pkl
│
├── requirements.txt
├── README.md
└── .gitignore
```

## Installation & Setup

### 1. Clone the repository

```powershell
git clone https://github.com/yilienl/enterprise-research-assistant.git
cd enterprise-research-assistant
```

### 2. Create and activate a virtual environment

```powershell
python -m venv .venv-v1.5
.\.venv-v1.5\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root.

Configure the LLM provider and model settings according to `app/llm.py`.

Do not commit API keys or other secrets to version control.

### 5. Run the application

```powershell
uvicorn app.main:app --reload
```

Open the interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/research` | Create a research task |
| GET | `/research/{task_id}` | Retrieve task status and research results |
| POST | `/rag/ask` | Ask a question using internal knowledge retrieval |

### Example: Create a Research Task

**Request**

```http
POST /research
Content-Type: application/json
```

```json
{
  "question": "Compare vLLM and SGLang, including their architecture and performance."
}
```

**Response**

The API returns a task ID that can be used to retrieve the research status and result.

```json
{
  "task_id": "your-task-id",
  "status": "running"
}
```

### Example: Retrieve Research Results

```http
GET /research/{task_id}
```

The response includes the task status and research result, including sub-task evidence and the final report when processing is completed.

### Example: RAG Query

```http
POST /rag/ask
Content-Type: application/json
```

```json
{
  "question": "What is FastAPI?"
}
```

The response includes the generated answer, retrieved documents, sources, and grounding results.

## Testing

Run the test suite:

```powershell
.\.venv-v1.5\Scripts\python.exe -m unittest discover -s app\tests -v
```

The tests cover:

- Research task management and database operations.
- Planner and LLM provider behavior.
- Document ingestion and vector store operations.
- RAG retrieval and API functionality.
- Evidence evaluation and source management.
- Worker processing, concurrency, cancellation, and recovery.
- External source analysis and task lifecycle handling.

Mocked LLM responses are used where appropriate to avoid unnecessary real model inference during testing.

## Current Limitations

- The current Search Provider uses `MockSearchProvider`; it does not perform live web searches.
- The embedding implementation uses TF-IDF rather than a pretrained semantic embedding model.
- TF-IDF retrieval relies on lexical similarity and may not capture deeper semantic relationships.
- Vector search uses local in-memory computation rather than a dedicated vector database.
- SQLite is used for persistence and is not intended as a distributed production database.
- FastAPI BackgroundTasks provide in-process background execution rather than a durable distributed job queue.
- Pickle files should only be loaded from trusted sources.
- Prompt injection defenses and citation grounding are basic and do not guarantee complete protection or factual correctness.

## Future Improvements

- Integrate pretrained semantic embedding models.
- Add a production-grade vector database.
- Implement hybrid retrieval and reranking.
- Integrate real external search APIs.
- Explore LangChain and LangGraph for more advanced orchestration.
- Add MCP-based tool integrations.
- Improve monitoring, deployment, and production reliability.

## License

This project is intended for learning, portfolio demonstration, and exploration of enterprise-oriented LLM application architecture.