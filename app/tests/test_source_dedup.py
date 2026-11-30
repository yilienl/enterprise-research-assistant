import uuid

from app.database import (
    init_db,
    create_task,
    add_source,
    get_pending_sources
)

# Step 1: 初始化資料庫
init_db()

# Step 2: 建立一個新的 Research Task
task_id = str(uuid.uuid4())

create_task(
    task_id=task_id,
    question="Test URL deduplication"
)

# Step 3: 新增兩筆不同 Source ID，但相同 URL
add_source(
    task_id,
    "source_001",
    "https://example.com/vllm",
    title="vLLM Documentation",
    snippet="An overview of vLLM inference engine."
)

add_source(
    task_id,
    "source_002",
    "https://example.com/vllm"
)

# Step 4: 查詢資料庫
sources = get_pending_sources(task_id)

print("Number of sources:", len(sources))

for source in sources:
    print("Source ID:", source["source_id"])
    print("URL:", source["url"])
    print("Title:", source["title"])
    print("Snippet:", source["snippet"])