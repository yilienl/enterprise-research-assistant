import uuid
import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app.planner import ResearchPlan, create_research_plan
from app.database import init_db, create_task, get_task, update_task_status
from pathlib import Path
from app.vector_store import VectorStore
from app.rag import answer_question


app = FastAPI(
    title="Enterprise Research Assistant",
    version="1.0.0"
)


class ResearchRequest(BaseModel):
    question: str

class RAGRequest(BaseModel):
    question: str


class DocumentMetadata(BaseModel):
    source: str
    chunk_index: int


class RetrievedDocument(BaseModel):
    document: str
    score: float
    metadata: DocumentMetadata


class SourceCitation(BaseModel):
    source_id: int
    source: str
    chunk_indices: list[int]
    scores: list[float]


class GroundingResult(BaseModel):
    claim: str
    source_id: int
    grounded: bool
    overlap_score: float
    reason: str


class RAGResponse(BaseModel):
    question: str
    answer: str
    retrieved_documents: list[RetrievedDocument]
    sources: list[SourceCitation]
    grounding_results: list[GroundingResult] = []

class ResearchResponse(BaseModel):
    task_id: str
    question: str
    status: str
    plan: ResearchPlan

@app.on_event("startup")
def startup():
    init_db()

    vector_store = VectorStore()

    vector_store_path = (
        Path(__file__).resolve().parent.parent
        / "data"
        / "vector_store.pkl"
    )

    if vector_store_path.exists():
        vector_store.load(str(vector_store_path))
    else:
        print(
            "Warning: Vector store not found. "
            "RAG retrieval will return no documents."
        )

    app.state.vector_store = vector_store


@app.post("/rag/ask", response_model=RAGResponse)
def ask_rag(request: RAGRequest):

    try:
        result = answer_question(
            question=request.question,
            vector_store=app.state.vector_store,
            top_k=3
        )

        return {
            "question": result["question"],
            "answer": result["answer"],
            "retrieved_documents": result["retrieved_documents"],
            "sources": result["sources"],
            "grounding_results": result.get("grounding_results", [])
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


@app.post("/research", response_model=ResearchResponse)
def create_research(request: ResearchRequest):

    # Step 1: Ask the Planner to create a research plan
    plan = create_research_plan(request.question)

    # Step 2: Convert ResearchPlan into JSON string
    plan_json = json.dumps(
        plan.model_dump(),
        ensure_ascii=False
    )

    # Step 3: Generate a unique task ID
    task_id = str(uuid.uuid4())

    # Step 4: Save task and plan into database
    create_task(
        task_id=task_id,
        question=request.question,
        plan=plan_json
    )

    # Step 5: Retrieve task information
    task = get_task(task_id)

    # Step 6: Return task information and research plan
    return {
        **task,
        "plan": plan
    }

@app.get("/research/{task_id}")
def get_research(task_id: str):

    task = get_task(task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    return task

@app.patch("/research/{task_id}/status")
def change_task_status(task_id: str, status: str):

    task = get_task(task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    update_task_status(task_id, status)

    return get_task(task_id)
