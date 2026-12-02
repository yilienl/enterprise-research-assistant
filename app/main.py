import uuid
import json
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from app.planner import ResearchPlan, create_research_plan
from pathlib import Path
from app.vector_store import VectorStore
from app.rag import answer_question, retrieve_and_build_prompt
from app.worker import run_worker
from app.source_manager import build_search_queries, save_search_results
from app.search_provider import MockSearchProvider
from app.evidence_evaluator import evaluate_evidence

from app.database import (
    init_db,
    create_task,
    get_task,
    update_task_status,
    update_task_plan,
    are_sources_completed,
    get_completed_sources,
)

from app.report_synthesizer import synthesize_report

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



def run_research_workflow(task_id: str, question: str, plan: ResearchPlan):

    try:
        vector_store = app.state.vector_store
        search_provider = MockSearchProvider()

        search_results = []
        sub_task_results = []

        # Step 1: RAG Retrieval and Evidence Evaluation
        for sub_question in plan.sub_questions:

            print(f"\nProcessing sub-question: {sub_question}")

            rag_result = retrieve_and_build_prompt(
                question=sub_question,
                vector_store=vector_store,
                top_k=3
            )

            evaluation = evaluate_evidence(
                sub_question=sub_question,
                context=rag_result["context"]
            )

            # Step 2: Conditional Web Search
            web_sources = []

            if evaluation["needs_web_search"]:
                print(f"Web search required: {sub_question}")

                web_sources = search_provider.search(sub_question)
                search_results.extend(web_sources)

            else:
                print(f"Internal evidence is sufficient: {sub_question}")

            # Step 3: Preserve sub-task evidence
            sub_task_results.append({
                "sub_question": sub_question,
                "retrieved_documents": rag_result["retrieved_documents"],
                "internal_sources": rag_result["sources"],
                "context": rag_result["context"],
                "evaluation": evaluation,
                "web_sources": web_sources
            })

        # Step 4: Save external sources
        save_search_results(
            task_id=task_id,
            results=search_results
        )

        # Step 5: Save intermediate research evidence
        research_result = {
            "question": question,
            "sub_tasks": sub_task_results
        }

        update_task_status(
            task_id=task_id,
            status="running",
            result=json.dumps(research_result, ensure_ascii=False)
        )

        # Step 6: Check task status before starting Worker
        task = get_task(task_id)

        if task is None or task["status"] != "running":
            print("Research workflow stopped.")
            return

        # Step 7: Process external sources
        run_worker(task_id, finalize_task=False)

        # Step 8: Check task status
        task = get_task(task_id)

        if task is None or task["status"] in (
            "cancel_requested",
            "cancelled",
            "failed"
        ):
            print("Research workflow stopped.")
            return

        # Step 9: Ensure all external sources are completed
        if not are_sources_completed(task_id):
            raise RuntimeError(
                "Research workflow stopped because some external sources "
                "are unfinished."
            )

        # Step 10: Retrieve completed external sources
        completed_sources = get_completed_sources(task_id)

        # Step 11: Final Report Synthesis
        final_report = synthesize_report(
            question=question,
            sub_task_results=sub_task_results,
            completed_sources=completed_sources
        )

        # Step 12: Save final report and complete task
        research_result["final_report"] = final_report

        update_task_status(
            task_id=task_id,
            status="completed",
            result=json.dumps(research_result, ensure_ascii=False)
        )

        print("Final research report generated.")
        print("Research task completed!")

    except Exception as e:
        print(f"Research workflow failed: {e}")

        try:
            update_task_status(
                task_id=task_id,
                status="failed",
                result=json.dumps({
                    "question": question,
                    "error": str(e)
                }, ensure_ascii=False)
            )

        except Exception as update_error:
            print(f"Failed to update task status: {update_error}")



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
def create_research(
    request: ResearchRequest,
    background_tasks: BackgroundTasks
):

    # Step 1: Generate a unique task ID
    task_id = str(uuid.uuid4())

    # Step 2: Create task before planning
    create_task(
        task_id=task_id,
        question=request.question
    )

    try:
        # Step 3: Ask the Planner to create a research plan
        plan = create_research_plan(request.question)

        # Step 4: Convert ResearchPlan into JSON string
        plan_json = json.dumps(
            plan.model_dump(),
            ensure_ascii=False
        )

        # Step 5: Save task and plan
        update_task_plan(
            task_id=task_id,
            plan=plan_json
        )

        # Step 6: Schedule research workflow
        background_tasks.add_task(
            run_research_workflow,
            task_id,
            request.question,
            plan
        )

        # Step 7: Retrieve task information
        task = get_task(task_id)

        # Step 8: Return task information and research plan
        return {
            **task,
            "plan": plan
        }

    except Exception as e:
        print(f"Failed to create research plan: {e}")

        update_task_status(
            task_id=task_id,
            status="failed",
            result=json.dumps({
                "question": request.question,
                "error": str(e)
            }, ensure_ascii=False)
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to create research plan."
        )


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
