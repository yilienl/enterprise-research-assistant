
import time
import threading
import uuid

from app.database import (
    init_db,
    create_task,
    add_source,
    claim_next_source,
    complete_source,
    get_source
)


def worker_a(task_id):
    worker_id = "worker_A"

    source = claim_next_source(
        task_id=task_id,
        worker_id=worker_id,
        lease_seconds=3
    )

    print("A claimed:", source)

    print("A starts LLM request...")
    time.sleep(8)

    print("A receives LLM result.")

    try:
        complete_source(
            task_id=task_id,
            source_id="source_001",
            content="Result from A",
            worker_id=worker_id,
            fencing_token=source["fencing_token"]
        )

        print("A write succeeded.")

    except RuntimeError as e:
        print("A write rejected:", e)


def worker_b(task_id):
    time.sleep(4)

    worker_id = "worker_B"

    source = claim_next_source(
        task_id=task_id,
        worker_id=worker_id,
        lease_seconds=15
    )

    print("B claimed:", source)

    print("B starts LLM request...")
    time.sleep(2)

    complete_source(
        task_id=task_id,
        source_id="source_001",
        content="Result from B",
        worker_id=worker_id,
        fencing_token=source["fencing_token"]
    )

    print("B write succeeded.")


def main():
    init_db()

    task_id = str(uuid.uuid4())

    create_task(task_id, "Concurrent worker test")

    add_source(
        task_id,
        "source_001",
        "https://example.com/1"
    )

    thread_a = threading.Thread(
        target=worker_a,
        args=(task_id,)
    )

    thread_b = threading.Thread(
        target=worker_b,
        args=(task_id,)
    )

    thread_a.start()
    thread_b.start()

    thread_a.join()
    thread_b.join()

    print("\nFinal database state:")
    print(get_source(task_id, "source_001"))


if __name__ == "__main__":
    main()
