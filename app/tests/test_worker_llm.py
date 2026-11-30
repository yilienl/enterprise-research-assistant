import uuid

from app.database import (
    init_db,
    create_task,
    add_source,
    get_pending_sources
)

from app.worker import run_worker


init_db()

task_id = str(uuid.uuid4())

# Create a new research task
create_task(
    task_id=task_id,
    question="Compare vLLM and SGLang"
)

# Add research sources
add_source(
    task_id=task_id,
    source_id="vllm_001",
    url="https://example.com/vllm",
    title="vLLM Documentation",
    snippet="An overview of vLLM inference engine."
)

add_source(
    task_id=task_id,
    source_id="sglang_001",
    url="https://example.com/sglang",
    title="SGLang Documentation",
    snippet="An overview of SGLang inference engine."
)

print("Task ID:", task_id)

# Start worker
run_worker(task_id)