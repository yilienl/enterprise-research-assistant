from pathlib import Path
import sqlite3

DATABASE_URL = Path(__file__).resolve().parent.parent / "research.db"


def get_connection():
    conn = sqlite3.connect(DATABASE_URL)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    # 建立研究任務資料表
    conn.execute("""
        CREATE TABLE IF NOT EXISTS research_tasks (
            task_id TEXT PRIMARY KEY,
            question TEXT NOT NULL,
            status TEXT NOT NULL,
            result TEXT
        )
    """)

    columns = [
        row["name"]
        for row in conn.execute(
            "PRAGMA table_info(research_tasks)"
        ).fetchall()
    ]

    if "plan" not in columns:
        conn.execute("""
            ALTER TABLE research_tasks
            ADD COLUMN plan TEXT
        """)

    # 建立研究來源資料表
    conn.execute("""
        CREATE TABLE IF NOT EXISTS research_sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT NOT NULL,
            source_id TEXT NOT NULL,
            url TEXT NOT NULL,
            status TEXT NOT NULL,
            content TEXT,
            UNIQUE(task_id, source_id),
            FOREIGN KEY(task_id)
                REFERENCES research_tasks(task_id)
        )
    """)

    conn.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS
        idx_unique_task_url
        ON research_sources(task_id, url)
    """)

    # 檢查 research_sources 目前有哪些欄位
    columns = {
        row["name"]
        for row in conn.execute(
            "PRAGMA table_info(research_sources)"
        ).fetchall()
    }

    # 如果沒有 worker_id，就新增
    if "worker_id" not in columns:
        conn.execute("""
            ALTER TABLE research_sources
            ADD COLUMN worker_id TEXT
        """)

    # 如果沒有 lease_expires_at，就新增
    if "lease_expires_at" not in columns:
        conn.execute("""
            ALTER TABLE research_sources
            ADD COLUMN lease_expires_at INTEGER
        """)

    # 如果沒有 fencing_token，就新增
    if "fencing_token" not in columns:
        conn.execute("""
            ALTER TABLE research_sources
            ADD COLUMN fencing_token INTEGER NOT NULL DEFAULT 0
        """)

    if "title" not in columns:
        conn.execute("""
            ALTER TABLE research_sources
            ADD COLUMN title TEXT
        """)

    if "snippet" not in columns:
        conn.execute("""
            ALTER TABLE research_sources
            ADD COLUMN snippet TEXT
        """)

    if "analysis_result" not in columns:
        conn.execute("""
            ALTER TABLE research_sources
            ADD COLUMN analysis_result TEXT
        """)

    conn.commit()
    conn.close()


def create_task(task_id, question, plan=None):
    conn = get_connection()

    conn.execute(
        """
        INSERT INTO research_tasks (
            task_id,
            question,
            status,
            plan
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            task_id,
            question,
            "pending",
            plan
        )
    )

    conn.commit()
    conn.close()



def update_task_plan(task_id, plan):
    conn = get_connection()

    try:
        conn.execute(
            """
            UPDATE research_tasks
            SET plan = ?
            WHERE task_id = ?
            AND status = 'pending'
            """,
            (plan, task_id)
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_task(task_id):
    conn = get_connection()

    row = conn.execute(
        """
        SELECT *
        FROM research_tasks
        WHERE task_id = ?
        """,
        (task_id,)
    ).fetchone()

    conn.close()

    if row is None:
        return None

    task = dict(row)

    return task

def update_task_status(task_id, status, result=None):
    conn = get_connection()

    try:
        conn.execute(
            """
            UPDATE research_tasks
            SET status = ?,
                result = COALESCE(?, result)
            WHERE task_id = ?
              AND status NOT IN ( 'cancel_requested','cancelled','completed')
            """,
            (status, result, task_id)
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def request_task_cancellation(task_id):
    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            UPDATE research_tasks
            SET status = 'cancel_requested'
            WHERE task_id = ?
            AND status IN ('pending', 'running')
            """,
            (task_id,)
        )

        conn.commit()

        return cursor.rowcount == 1

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def add_source(
    task_id,
    source_id,
    url,
    title=None,
    snippet=None,
    content=None
):
    conn = get_connection()

    try:
        conn.execute(
            """
            INSERT INTO research_sources
            (task_id, source_id, url, status, title, snippet, content)
            VALUES (?, ?, ?, 'pending', ?, ?, ?)
            ON CONFLICT DO NOTHING
            """,
            (
                task_id,
                source_id,
                url,
                title,
                snippet,
                content
            )
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

def get_pending_sources(task_id):
    conn = get_connection()

    rows = conn.execute(
        """
        SELECT *
        FROM research_sources
        WHERE task_id = ?
        AND status != 'completed'
        """,
        (task_id,)
    ).fetchall()

    conn.close()

    return [dict(row) for row in rows]



def get_completed_sources(task_id):
    conn = get_connection()

    try:
        rows = conn.execute("""
            SELECT
                source_id,
                title,
                url,
                snippet,
                content,
                analysis_result
            FROM research_sources
            WHERE task_id = ?
            AND status = 'completed'
            ORDER BY id
        """, (task_id,)).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


def complete_source(task_id, source_id, content, worker_id, fencing_token):
    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        cursor = conn.execute("""
            UPDATE research_sources
            SET analysis_result = ?,
                status = 'completed',
                worker_id = NULL,
                lease_expires_at = NULL
            WHERE task_id = ?
            AND source_id = ?
            AND worker_id = ?
            AND fencing_token = ?
            AND status = 'processing'
            AND lease_expires_at >= CAST(strftime('%s', 'now') AS INTEGER)
        """, (
            content,
            task_id,
            source_id,
            worker_id,
            fencing_token
        ))

        if cursor.rowcount == 0:
            raise RuntimeError(
                "Worker lost ownership of this source"
            )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

def renew_lease(task_id, source_id, worker_id, fencing_token, lease_seconds=15):
    conn = get_connection()

    try:
        cursor = conn.execute("""
            UPDATE research_sources
            SET lease_expires_at =
                CAST(strftime('%s', 'now') AS INTEGER) + ?
            WHERE task_id = ?
            AND source_id = ?
            AND worker_id = ?
            AND fencing_token = ?
            AND status = 'processing'
            AND lease_expires_at >= CAST(strftime('%s', 'now') AS INTEGER)
        """, (
            lease_seconds,
            task_id,
            source_id,
            worker_id,
            fencing_token
        ))

        conn.commit()

        return cursor.rowcount == 1

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

def claim_next_source(task_id, worker_id, lease_seconds=15):
    conn = get_connection()

    try:
        # 取得 SQLite 寫入鎖
        conn.execute("BEGIN IMMEDIATE")

        task = conn.execute(
            """
            SELECT status
            FROM research_tasks
            WHERE task_id = ?
            """,
            (task_id,)
        ).fetchone()

        if task is None or task["status"] != "running":
            conn.rollback()
            return None

        # 找出可以領取的來源
        row = conn.execute("""
            SELECT *
            FROM research_sources
            WHERE task_id = ?
            AND (
                status = 'pending'
                OR (
                    status = 'processing'
                    AND lease_expires_at <= CAST(strftime('%s', 'now') AS INTEGER)
                )
            )
            ORDER BY id
            LIMIT 1
        """, (task_id,)).fetchone()

        if row is None:
            conn.commit()
            return None

        # 更新 Worker、Lease 和 Fencing Token
        conn.execute("""
            UPDATE research_sources
            SET status = 'processing',
                worker_id = ?,
                lease_expires_at = CAST(strftime('%s', 'now') AS INTEGER) + ?,
                fencing_token = fencing_token + 1
            WHERE task_id = ? AND source_id = ?
        """, (
            worker_id,
            lease_seconds,
            task_id,
            row["source_id"]
        ))

        # 取得更新後的資料
        updated_row = conn.execute("""
            SELECT *
            FROM research_sources
            WHERE task_id = ? AND source_id = ?
        """, (task_id, row["source_id"])).fetchone()

        conn.commit()

        return dict(updated_row)

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

def get_source(task_id, source_id):
    conn = get_connection()

    row = conn.execute(
        """
        SELECT *
        FROM research_sources
        WHERE task_id = ?
        AND source_id = ?
        """,
        (task_id, source_id)
    ).fetchone()

    conn.close()

    if row is None:
        return None

    return dict(row)


def is_task_cancel_requested(task_id):
    conn = get_connection()

    try:
        row = conn.execute(
            """
            SELECT status
            FROM research_tasks
            WHERE task_id = ?
            """,
            (task_id,)
        ).fetchone()

        if row is None:
            return False

        return row["status"] == "cancel_requested"

    finally:
        conn.close()


def mark_task_cancelled(task_id):
    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            UPDATE research_tasks
            SET status = 'cancelled'
            WHERE task_id = ?
            AND status = 'cancel_requested'
            """,
            (task_id,)
        )

        conn.commit()

        return cursor.rowcount == 1

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def start_task(task_id):
    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        row = conn.execute(
            """
            SELECT status
            FROM research_tasks
            WHERE task_id = ?
            """,
            (task_id,)
        ).fetchone()

        if row is None:
            conn.rollback()
            return False

        status = row["status"]

        if status == "pending":
            conn.execute(
                """
                UPDATE research_tasks
                SET status = 'running'
                WHERE task_id = ?
                """,
                (task_id,)
            )

            conn.commit()
            return True

        if status == "running":
            conn.commit()
            return True

        conn.rollback()
        return False

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def are_sources_completed(task_id):
    conn = get_connection()

    try:
        row = conn.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(
                    CASE WHEN status != 'completed'
                    THEN 1 ELSE 0 END
                ) AS unfinished
            FROM research_sources
            WHERE task_id = ?
        """, (task_id,)).fetchone()

        return row["unfinished"] in (None, 0)

    finally:
        conn.close()



def mark_task_completed_if_ready(task_id):
    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        cursor = conn.execute(
            """
            UPDATE research_tasks
            SET status = 'completed'
            WHERE task_id = ?
            AND status = 'running'

            AND EXISTS (
                SELECT 1
                FROM research_sources
                WHERE task_id = ?
            )

            AND NOT EXISTS (
                SELECT 1
                FROM research_sources
                WHERE task_id = ?
                AND status != 'completed'
            )
            """,
            (task_id, task_id, task_id)
        )

        conn.commit()

        return cursor.rowcount == 1

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

def cancel_source(task_id, source_id, worker_id, fencing_token):
    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        cursor = conn.execute(
            """
            UPDATE research_sources
            SET status = 'cancelled',
                worker_id = NULL,
                lease_expires_at = NULL
            WHERE task_id = ?
            AND source_id = ?
            AND worker_id = ?
            AND fencing_token = ?
            AND status = 'processing'
            """,
            (task_id, source_id, worker_id, fencing_token)
        )

        conn.commit()

        return cursor.rowcount == 1

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def mark_task_cancelled_if_stopped(task_id):
    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        cursor = conn.execute(
            """
            UPDATE research_tasks
            SET status = 'cancelled'
            WHERE task_id = ?
            AND status = 'cancel_requested'

            AND NOT EXISTS (
                SELECT 1
                FROM research_sources
                WHERE task_id = ?
                AND status = 'processing'
            )
            """,
            (task_id, task_id)
        )

        conn.commit()

        return cursor.rowcount == 1

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def cancel_expired_sources(task_id):
    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        cursor = conn.execute(
            """
            UPDATE research_sources
            SET status = 'cancelled',
                worker_id = NULL,
                lease_expires_at = NULL
            WHERE task_id = ?
            AND status = 'processing'
            AND lease_expires_at <= CAST(strftime('%s', 'now') AS INTEGER)
            AND EXISTS (
                SELECT 1
                FROM research_tasks
                WHERE task_id = ?
                AND status = 'cancel_requested'
            )
            """,
            (task_id, task_id)
        )

        conn.commit()

        return cursor.rowcount

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

def get_tasks_needing_recovery():
    conn = get_connection()

    try:
        rows = conn.execute(
            """
            SELECT task_id
            FROM research_tasks
            WHERE status IN ('running', 'cancel_requested')
            """
        ).fetchall()

        return [row["task_id"] for row in rows]

    finally:
        conn.close()


def cancel_pending_sources(task_id):
    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        cursor = conn.execute(
            """
            UPDATE research_sources
            SET status = 'cancelled'
            WHERE task_id = ?
            AND status = 'pending'
            AND EXISTS (
                SELECT 1
                FROM research_tasks
                WHERE task_id = ?
                AND status = 'cancel_requested'
            )
            """,
            (task_id, task_id)
        )

        conn.commit()

        return cursor.rowcount

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
