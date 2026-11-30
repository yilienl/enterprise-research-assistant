from app.database import (
    init_db,
    create_task,
    add_source
)

from app.worker import run_worker

import uuid


def main():
    init_db()

    task_id = str(uuid.uuid4())

    create_task(
        task_id=task_id,
        question="Test research task"
    )

    add_source(
        task_id=task_id,
        source_id="source_001",
        url="https://example.com/1"
    )

    add_source(
        task_id=task_id,
        source_id="source_002",
        url="https://example.com/2"
    )

    print(f"Task ID: {task_id}")

    run_worker(task_id)


if __name__ == "__main__":
    main()