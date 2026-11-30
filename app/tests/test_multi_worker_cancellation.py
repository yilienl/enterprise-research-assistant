
import threading
import time
import uuid

from app.database import (
    create_task,
    add_source,
    get_task,
    get_source,
    request_task_cancellation
)

from app.worker import run_worker


task_id = str(uuid.uuid4())

# 建立 Task
create_task(
    task_id=task_id,
    question="Test multi-worker cancellation"
)

# 建立三個 Sources
for i in range(1, 4):
    add_source(
        task_id=task_id,
        source_id=f"source_{i:03d}",
        url=f"https://example.com/{i}"
    )

# 啟動兩個 Workers
worker_a = threading.Thread(
    target=run_worker,
    args=(task_id,)
)

worker_b = threading.Thread(
    target=run_worker,
    args=(task_id,)
)

worker_a.start()
worker_b.start()

# 等待兩個 Workers 開始工作
time.sleep(5)

print("\nUser requests cancellation!\n")

success = request_task_cancellation(task_id)

print("Cancellation requested:", success)

# 等待 Workers 結束
worker_a.join()
worker_b.join()

# 檢查最終結果
print("\nFinal task status:")
print(get_task(task_id))

print("\nFinal source records:")

for i in range(1, 4):
    source_id = f"source_{i:03d}"
    print(source_id, get_source(task_id, source_id))
