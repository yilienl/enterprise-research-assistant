
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.database import (
    init_db,
    create_task,
    add_source,
    get_source,
    get_task
)
from app.worker import run_worker


class TestWorkerLLM(unittest.TestCase):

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
    def test_worker_processes_sources(self, mock_analyze):
        mock_analyze.return_value = "Mock analysis result."

        task_id = "test_worker_task"

        create_task(
            task_id=task_id,
            question="Compare vLLM and SGLang"
        )

        add_source(
            task_id=task_id,
            source_id="vllm_001",
            url="https://example.com/vllm",
            title="vLLM Documentation",
            snippet="An overview of vLLM inference engine."
        )

        add_source(
            task_id=task_id,
            source_id="sglang_001",
            url="https://example.com/sglang",
            title="SGLang Documentation",
            snippet="An overview of SGLang inference engine."
        )

        run_worker(task_id)

        # Verify that both sources were analyzed.
        self.assertEqual(mock_analyze.call_count, 2)

        # Verify that both source results were saved.
        for source_id in ("vllm_001", "sglang_001"):
            source = get_source(task_id, source_id)

            self.assertEqual(source["status"], "completed")
            self.assertEqual(
                source["analysis_result"],
                "Mock analysis result."
            )

        # Verify that the research task was completed.
        task = get_task(task_id)
        self.assertEqual(task["status"], "completed")


if __name__ == "__main__":
    unittest.main()
