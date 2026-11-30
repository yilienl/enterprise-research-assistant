
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from app.database import (
    init_db,
    create_task,
    add_source,
    get_task,
    get_source,
    request_task_cancellation
)
from app.worker import run_worker


class TestMultiWorkerCancellation(unittest.TestCase):

    def setUp(self):
        self.temp_db = tempfile.NamedTemporaryFile(
            suffix=".db",
            delete=False
        )
        self.temp_db.close()

        self.db_patcher = patch(
            "app.database.DATABASE_URL",
            Path(self.temp_db.name)
        )
        self.db_patcher.start()

        init_db()

    def tearDown(self):
        self.db_patcher.stop()

        if os.path.exists(self.temp_db.name):
            os.remove(self.temp_db.name)

    @patch("app.worker.analyze_source")
    def test_multi_worker_cancellation(self, mock_analyze):

        started_sources = set()
        lock = threading.Lock()

        two_workers_started = threading.Event()
        release_llm = threading.Event()

        def mock_analysis(**kwargs):
            with lock:
                started_sources.add(kwargs["url"])

                if len(started_sources) >= 2:
                    two_workers_started.set()

            # 暫停 LLM，等待測試發出取消請求
            if not release_llm.wait(timeout=10):
                raise TimeoutError("Mock LLM was not released")

            return "Mock analysis result."

        mock_analyze.side_effect = mock_analysis

        task_id = "multi_worker_cancel_test"

        create_task(
            task_id=task_id,
            question="Test multi-worker cancellation"
        )

        for i in range(1, 4):
            add_source(
                task_id=task_id,
                source_id=f"source_{i:03d}",
                url=f"https://example.com/{i}"
            )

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

        try:
            # 確認兩個 Worker 都已進入 Mock LLM
            self.assertTrue(
                two_workers_started.wait(timeout=5),
                "Two workers did not start processing."
            )

            with lock:
                self.assertEqual(len(started_sources), 2)

            # 確認目前有兩筆 Source 正在處理
            for i in range(1, 4):
                source = get_source(
                    task_id,
                    f"source_{i:03d}"
                )

                if source["url"] in started_sources:
                    self.assertEqual(
                        source["status"],
                        "processing"
                    )

            # 使用者發出取消請求
            success = request_task_cancellation(task_id)
            self.assertTrue(success)

            task = get_task(task_id)
            self.assertEqual(task["status"], "cancel_requested")

        finally:
            # 釋放 Mock LLM，讓 Worker 有機會執行取消檢查
            release_llm.set()

            worker_a.join(timeout=10)
            worker_b.join(timeout=10)

        self.assertFalse(worker_a.is_alive())
        self.assertFalse(worker_b.is_alive())

        # 驗證 Task 最終狀態
        task = get_task(task_id)
        self.assertEqual(task["status"], "cancelled")

        # 驗證三個 Source 最終狀態
        for i in range(1, 4):
            source = get_source(
                task_id,
                f"source_{i:03d}"
            )

            self.assertEqual(
                source["status"],
                "cancelled"
            )


if __name__ == "__main__":
    unittest.main()
