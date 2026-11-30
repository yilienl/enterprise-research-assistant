import time
import threading

from app.database import (
    get_task,
    get_tasks_needing_recovery,
    cancel_expired_sources,
    mark_task_cancelled_if_stopped,
)

def recover_task(task_id):
    task = get_task(task_id)

    if task is None:
        return

    status = task["status"]

    if status == "cancel_requested":
        count = cancel_expired_sources(task_id)

        if count > 0:
            print(f"Recovered {count} expired source(s).")

        if mark_task_cancelled_if_stopped(task_id):
            print(f"Task {task_id} cancelled.")

def recovery_loop(stop_event, interval=5):
    print("Recovery Scheduler started.")

    while not stop_event.is_set():
        for task_id in get_tasks_needing_recovery():
            try:
                recover_task(task_id)

            except Exception as e:
                print(f"Recovery failed for task {task_id}: {e}")

        stop_event.wait(interval)

    print("Recovery Scheduler stopped.")

if __name__ == "__main__":
    stop_event = threading.Event()

    recovery_thread = threading.Thread(
        target=recovery_loop,
        args=(stop_event,),
        daemon=True
    )

    recovery_thread.start()

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("Stopping Recovery Scheduler...")
        stop_event.set()
        recovery_thread.join()

        print("Recovery Scheduler stopped.")