import time
import uuid
import threading
from app.database import (
    claim_next_source,
    complete_source,
    renew_lease,
    is_task_cancel_requested,
    mark_task_cancelled,
    start_task,
    mark_task_completed_if_ready,
    cancel_source,
    mark_task_cancelled_if_stopped,
    cancel_expired_sources,
    cancel_pending_sources,
    are_sources_completed,
)

from app.llm import analyze_source

def heartbeat_loop(task_id, source, stop_event):
    while not stop_event.wait(5):

        success = renew_lease(
            task_id=task_id,
            source_id=source["source_id"],
            worker_id=source["worker_id"],
            fencing_token=source["fencing_token"],
            lease_seconds=15
        )

        if not success:
            print("Heartbeat failed! Lease lost.")
            stop_event.set()
            return

        print(f"Heartbeat renewed: {source['source_id']}")

def process_source(task_id, source):
    source_id = source["source_id"]
    worker_id = source["worker_id"]
    fencing_token = source["fencing_token"]

    print(f"Processing: {source_id}")
    print(f"Worker: {worker_id}")
    print(f"Fencing Token: {fencing_token}")

    stop_event = threading.Event()

    heartbeat_thread = threading.Thread(
        target=heartbeat_loop,
        args=(task_id, source, stop_event),
        daemon=True
    )

    heartbeat_thread.start()

    try:
        # Step 1: Check cancellation before calling LLM
        if is_task_cancel_requested(task_id):
            print("Cancellation requested by user.")

            stop_event.set()
            heartbeat_thread.join()

            success = cancel_source(
                task_id=task_id,
                source_id=source_id,
                worker_id=worker_id,
                fencing_token=fencing_token
            )

            if success:
                print(f"Source cancelled: {source_id}")
            else:
                print(f"Failed to cancel source: {source_id}")

            return "cancelled"

        # Step 2: Analyze source using local LLM
        content = analyze_source(
            title=source["title"],
            url=source["url"],
            snippet=source["snippet"],
            content=source.get("content")
        )

        # Step 3: Check whether lease is still valid
        if stop_event.is_set():
            print("Worker lost lease.")
            return False

        # Step 4: Check cancellation after LLM response
        if is_task_cancel_requested(task_id):
            print("Cancellation requested by user.")

            stop_event.set()
            heartbeat_thread.join()

            success = cancel_source(
                task_id=task_id,
                source_id=source_id,
                worker_id=worker_id,
                fencing_token=fencing_token
            )

            if success:
                print(f"Source cancelled: {source_id}")
            else:
                print(f"Failed to cancel source: {source_id}")

            pending_count = cancel_pending_sources(task_id)

            if pending_count > 0:
                print(f"Cancelled {pending_count} pending source(s).")

            return "cancelled"

        # Step 5: Stop heartbeat thread
        stop_event.set()
        heartbeat_thread.join()

        # Step 6: Save LLM result into database
        complete_source(
            task_id=task_id,
            source_id=source_id,
            content=content,
            worker_id=worker_id,
            fencing_token=fencing_token
        )

        print(f"Completed: {source_id}")
        return True

    finally:
        stop_event.set()
        heartbeat_thread.join()

def run_worker(task_id, finalize_task=True):
    if not start_task(task_id):
        print("Cannot start task.")
        return
    worker_id = str(uuid.uuid4())

    print(f"Worker started: {worker_id}")

    while True:
        source = claim_next_source(
            task_id=task_id,
            worker_id=worker_id,
            lease_seconds=15
        )

        pending_count = cancel_pending_sources(task_id)

        if pending_count > 0:
            print(f"Cancelled {pending_count} pending source(s).")

        if source is None:

            if is_task_cancel_requested(task_id):

                count = cancel_expired_sources(task_id)

                if count > 0:
                    print(f"Recovered {count} expired source(s).")

                success = mark_task_cancelled_if_stopped(task_id)

                if success:
                    print("Task status updated to cancelled.")
                else:
                    print("Other workers may still be processing.")

                break

            if finalize_task:
                completed = mark_task_completed_if_ready(task_id)

                if completed:
                    print("Research task completed!")
                else:
                    print("No available source. Task may still be processing.")

            else:
                if are_sources_completed(task_id):
                    print("All external sources processed.")
                else:
                    print("Some external sources are still unfinished.")

            break

        result = process_source(task_id, source)

        if result == "cancelled":
            print("Worker stopping because task was cancelled.")

            count = cancel_expired_sources(task_id)

            if count > 0:
                print(f"Recovered {count} expired source(s).")

            success = mark_task_cancelled_if_stopped(task_id)

            if success:
                print("Task status updated to cancelled.")
            else:
                print("Other workers may still be processing.")

            break

        if result is False:
            print("Worker stopping because lease was lost.")
            break

