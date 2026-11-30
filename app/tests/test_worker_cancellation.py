
import time
import uuid
import threading

from app.database import (
    init_db,
    create_task,
    add_source,
    request_task_cancellation,
    get_task
)

from app.worker import run_worker


def main():
    init_db()

    task_id = str(uuid.uuid4())

    # Create research task
    create_task(
        task_id=task_id,
        question="Test worker cancellation"
    )

    # Add one research source
    add_source(
        task_id=task_id,
        source_id="source_001",
        url="https://example.com"
    )

    # Start worker in another thread
    worker_thread = threading.Thread(
        target=run_worker,
        args=(task_id,)
    )

    worker_thread.start()

    # Wait until worker starts processing
    time.sleep(5)

    # Simulate user requesting cancellation
    print("\nUser requests cancellation...")
    print(
        "Cancellation requested:",
        request_task_cancellation(task_id)
    )

    # Wait for worker to stop
    worker_thread.join()

    print("\nFinal task status:")
    print(get_task(task_id))


if __name__ == "__main__":
    main()
