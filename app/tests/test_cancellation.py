import uuid

from app.database import (
    init_db,
    create_task,
    get_task,
    request_task_cancellation
)


def main():
    init_db()

    task_id = str(uuid.uuid4())

    create_task(
        task_id=task_id,
        question="Test cancellation"
    )

    print("Before cancellation:")
    print(get_task(task_id))

    success = request_task_cancellation(task_id)

    print("\nCancellation requested:", success)

    print("\nAfter cancellation request:")
    print(get_task(task_id))


if __name__ == "__main__":
    main()