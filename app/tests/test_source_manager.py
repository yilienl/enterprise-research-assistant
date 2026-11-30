import uuid

from app.database import init_db, create_task, get_pending_sources
from app.source_manager import save_search_results

# 1. 初始化資料庫
init_db()

# 2. 建立 Task
task_id = str(uuid.uuid4())

create_task(
    task_id=task_id,
    question="Compare vLLM and SGLang"
)

# 3. 模擬搜尋引擎回傳結果
results = [
    {
        "title": "vLLM Documentation",
        "url": "https://example.com/vllm",
        "snippet": "An overview of vLLM."
    },
    {
        "title": "SGLang Documentation",
        "url": "https://example.com/sglang",
        "snippet": "An overview of SGLang."
    },
    {
        "title": "vLLM Documentation Duplicate",
        "url": "https://example.com/vllm",
        "snippet": "Duplicate result."
    }
]

# 4. 儲存搜尋結果
save_search_results(task_id, results)

# 5. 查詢資料庫
sources = get_pending_sources(task_id)

print("Number of sources:", len(sources))

for source in sources:
    print(source["title"])
    print(source["url"])
    print(source["snippet"])
    print("----------------")