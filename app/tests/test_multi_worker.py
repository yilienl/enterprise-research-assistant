import uuid
import threading

from app.database import (
    init_db,
    create_task,
    add_source,
    get_source,
    get_pending_sources,
    get_task
)

from app.worker import run_worker


def main():
    init_db()

    task_id = str(uuid.uuid4())

    create_task(
        task_id=task_id,
        question="Test multi-worker research"
    )

    # Add four research sources
    for i in range(1, 5):
        add_source(
            task_id=task_id,
            source_id=f"source_{i:03d}",
            url=f"https://example.com/{i}"
        )

    # Create two workers
    worker_a = threading.Thread(
        target=run_worker,
        args=(task_id,)
    )

    worker_b = threading.Thread(
        target=run_worker,
        args=(task_id,)
    )

    # Start both workers
    worker_a.start()
    worker_b.start()

    worker_a.join()
    worker_b.join()

    print("\nFinal task status:")
    print(get_task(task_id))

    print("\nFinal source records:")
    for i in range(1, 5):
        source_id = f"source_{i:03d}"

        print(
            source_id,
            get_source(task_id, source_id)
        )


if __name__ == "__main__":
    main()
