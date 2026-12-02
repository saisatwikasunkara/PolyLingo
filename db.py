"""Optional MySQL persistence for PolyLingo. Chat still works if MySQL is not configured."""
import os
import logging
from contextlib import contextmanager

import pymysql

logger = logging.getLogger(__name__)


def mysql_config():
    required = ["MYSQL_HOST", "MYSQL_USER", "MYSQL_DATABASE"]
    if not all(os.getenv(key, "").strip() for key in required):
        return None
    return {
        "host": os.getenv("MYSQL_HOST", "localhost"),
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "user": os.getenv("MYSQL_USER"),
        "password": os.getenv("MYSQL_PASSWORD", ""),
        "database": os.getenv("MYSQL_DATABASE"),
        "charset": "utf8mb4",
        "cursorclass": pymysql.cursors.DictCursor,
        "connect_timeout": 4,
        "autocommit": True,
    }


@contextmanager
def connection():
    config = mysql_config()
    if config is None:
        raise RuntimeError("MySQL is not configured. Set MYSQL_HOST, MYSQL_USER and MYSQL_DATABASE in .env.")
    conn = pymysql.connect(**config)
    try:
        yield conn
    finally:
        conn.close()


def save_exchange(conversation_id: str, user_text: str, assistant_text: str, language: str):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO conversations (conversation_id, language_code) VALUES (%s, %s) "
                "ON DUPLICATE KEY UPDATE updated_at=CURRENT_TIMESTAMP, language_code=VALUES(language_code)",
                (conversation_id, language),
            )
            cur.execute(
                "INSERT INTO messages (conversation_id, role, message_text) VALUES (%s, 'user', %s), (%s, 'assistant', %s)",
                (conversation_id, user_text, conversation_id, assistant_text),
            )


def save_evaluation(result: dict):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO evaluation_runs (dataset_name, algorithm, accuracy, precision_score, recall_score, f1_score, train_samples, test_samples) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                (result["dataset"], "TF-IDF + Logistic Regression", result["accuracy"],
                 result["precision_weighted"], result["recall_weighted"], result["f1_weighted"],
                 result["train_samples"], result["test_samples"]),
            )


def database_status():
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT DATABASE() AS db_name, 1 AS connected")
            return cur.fetchone()
