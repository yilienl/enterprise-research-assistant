
import uuid

from app.database import (
    init_db,
    create_task,
    request_task_cancellation,
    is_task_cancel_requested
)


def main():
    init_db()

    task_id = str(uuid.uuid4())

    create_task(
        task_id=task_id,
        question="Test cancellation check"
    )

    print("Before cancellation:")
    print(is_task_cancel_requested(task_id))

    request_task_cancellation(task_id)

    print("\nAfter cancellation:")
    print(is_task_cancel_requested(task_id))


if __name__ == "__main__":
    main()
