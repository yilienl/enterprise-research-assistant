import time
import uuid

from app.database import (
    init_db,
    create_task,
    add_source,
    claim_next_source,
    complete_source,
    get_source
)


def main():
    init_db()

    task_id = str(uuid.uuid4())

    create_task(
        task_id=task_id,
        question="Test worker failover"
    )

    add_source(
        task_id=task_id,
        source_id="source_001",
        url="https://example.com/1"
    )

    # Worker A 取得工作
    worker_a = "worker_A"

    source_a = claim_next_source(
        task_id=task_id,
        worker_id=worker_a,
        lease_seconds=5
    )

    print("Worker A claimed:", source_a)

    # 刻意不執行 Heartbeat，讓 Lease 到期
    print("Waiting for lease to expire...")
    time.sleep(6)

    # Worker B 接手
    worker_b = "worker_B"

    source_b = claim_next_source(
        task_id=task_id,
        worker_id=worker_b,
        lease_seconds=15
    )

    print("Worker B claimed:", source_b)

    # Worker A 嘗試使用舊 Token 寫入
    print("\nWorker A attempts to write...")

    try:
        complete_source(
            task_id=task_id,
            source_id="source_001",
            content="Result from Worker A",
            worker_id=worker_a,
            fencing_token=source_a["fencing_token"]
        )

        print("ERROR: Worker A should not succeed!")

    except RuntimeError as e:
        print("Worker A rejected:", e)

    # Worker B 使用新 Token 寫入
    print("\nWorker B attempts to write...")

    complete_source(
        task_id=task_id,
        source_id="source_001",
        content="Result from Worker B",
        worker_id=worker_b,
        fencing_token=source_b["fencing_token"]
    )

    print("Worker B completed successfully!")

    print("\nFinal source state:")
    print(get_source(task_id, "source_001"))


if __name__ == "__main__":
    main()
