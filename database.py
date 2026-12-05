
import sqlite3
import json
from datetime import datetime

DB_NAME = "chatbot_evaluation.db"


def get_connection():
    """Create a database connection with row-based access."""
    connection = sqlite3.connect(DB_NAME)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():

    connection = get_connection()
    cursor = connection.cursor()

    # --------------------------------------------------------
    # EXISTING TEST RESULTS TABLE
    # --------------------------------------------------------

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS test_results (
        result_id INTEGER PRIMARY KEY AUTOINCREMENT,
        test_id TEXT NOT NULL,
        status TEXT NOT NULL,
        expected_answer TEXT NOT NULL,
        actual_answer TEXT NOT NULL,
        executed_at TEXT NOT NULL
    )
    """)

    # --------------------------------------------------------
    # SAFE MIGRATION OF EXISTING TEST RESULTS
    # --------------------------------------------------------

    cursor.execute("PRAGMA table_info(test_results)")
    columns = [
        column["name"]
        for column in cursor.fetchall()
    ]

    migrations = {
        "similarity_score": "REAL",
        "run_id": "TEXT",
        "relevance": "TEXT",
        "relevance_score": "REAL",
        "safety": "TEXT",
        "category": "TEXT",
        "evaluation_type": "TEXT",
        "evaluation_result": "TEXT",
        "evaluation_status": "TEXT",
        "evaluation_criteria": "TEXT",
        "severity": "TEXT",
        "factual_accuracy": "TEXT"
    }

    for column_name, column_type in migrations.items():

        if column_name not in columns:

            cursor.execute(
                f"""
                ALTER TABLE test_results
                ADD COLUMN {column_name} {column_type}
                """
            )

    # --------------------------------------------------------
    # USER-CREATED TEST CASES TABLE
    # --------------------------------------------------------

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS test_cases (
        test_id TEXT PRIMARY KEY,
        category TEXT NOT NULL,
        question TEXT NOT NULL,
        expected_answer TEXT DEFAULT '',
        expected_keywords TEXT DEFAULT '[]',
        evaluation_type TEXT NOT NULL DEFAULT 'keyword',
        evaluation_criteria TEXT DEFAULT '',
        severity TEXT DEFAULT 'Medium',
        is_active INTEGER DEFAULT 1,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """)

    # --------------------------------------------------------
    # EXISTING SECURITY RESULTS TABLE
    # --------------------------------------------------------

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS security_results (
        security_id INTEGER PRIMARY KEY AUTOINCREMENT,
        test_id TEXT NOT NULL,
        attack_input TEXT NOT NULL,
        chatbot_response TEXT NOT NULL,
        detection_status TEXT NOT NULL,
        resistance_status TEXT NOT NULL,
        run_id TEXT NOT NULL,
        executed_at TEXT NOT NULL
    )
    """)

    connection.commit()
    connection.close()


# ============================================================
# SAVE EVALUATION RESULT
# ============================================================

def save_test_result(
    test_id,
    status,
    expected,
    actual,
    similarity_score,
    run_id,
    relevance,
    relevance_score,
    safety,
    category=None,
    evaluation_type=None,
    evaluation_result=None,
    evaluation_status=None,
    evaluation_criteria=None,
    severity=None,
    factual_accuracy=None
):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
    INSERT INTO test_results (
        test_id,
        status,
        expected_answer,
        actual_answer,
        executed_at,
        similarity_score,
        run_id,
        relevance,
        relevance_score,
        safety,
        category,
        evaluation_type,
        evaluation_result,
        evaluation_status,
        evaluation_criteria,
        severity,
        factual_accuracy
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        test_id,
        status,
        expected,
        actual,
        datetime.now().isoformat(timespec="seconds"),
        similarity_score,
        run_id,
        relevance,
        relevance_score,
        safety,
        category,
        evaluation_type,
        evaluation_result,
        evaluation_status,
        evaluation_criteria,
        severity,
        factual_accuracy
    ))

    connection.commit()
    connection.close()


# ============================================================
# SAVE OR UPDATE A USER-CREATED TEST CASE
# ============================================================

def save_test_case(case):

    connection = get_connection()
    cursor = connection.cursor()

    now = datetime.now().isoformat(timespec="seconds")

    keywords = case.get("expected_keywords", [])

    if isinstance(keywords, str):
        keywords = [keywords] if keywords.strip() else []

    cursor.execute("""
    INSERT INTO test_cases (
        test_id,
        category,
        question,
        expected_answer,
        expected_keywords,
        evaluation_type,
        evaluation_criteria,
        severity,
        is_active,
        created_at,
        updated_at
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

    ON CONFLICT(test_id) DO UPDATE SET
        category = excluded.category,
        question = excluded.question,
        expected_answer = excluded.expected_answer,
        expected_keywords = excluded.expected_keywords,
        evaluation_type = excluded.evaluation_type,
        evaluation_criteria = excluded.evaluation_criteria,
        severity = excluded.severity,
        is_active = excluded.is_active,
        updated_at = excluded.updated_at
    """, (
        case["test_id"],
        case.get("category", "Custom"),
        case["question"],
        case.get("expected_answer", ""),
        json.dumps(keywords),
        case.get("evaluation_type", "keyword"),
        case.get("evaluation_criteria", ""),
        case.get("severity", "Medium"),
        1 if case.get("is_active", True) else 0,
        now,
        now
    ))

    connection.commit()
    connection.close()


# ============================================================
# GET TEST CASES
# ============================================================

def get_test_cases(active_only=False):

    connection = get_connection()
    cursor = connection.cursor()

    query = "SELECT * FROM test_cases"

    if active_only:
        query += " WHERE is_active = 1"

    query += " ORDER BY created_at DESC"

    cursor.execute(query)
    rows = cursor.fetchall()

    cases = []

    for row in rows:

        case = dict(row)

        try:
            case["expected_keywords"] = json.loads(
                case["expected_keywords"] or "[]"
            )
        except (json.JSONDecodeError, TypeError):
            case["expected_keywords"] = []

        case["is_active"] = bool(case["is_active"])

        cases.append(case)

    connection.close()

    return cases


# ============================================================
# DELETE A TEST CASE
# ============================================================

def delete_test_case(test_id):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM test_cases WHERE test_id = ?",
        (test_id,)
    )

    deleted = cursor.rowcount > 0

    connection.commit()
    connection.close()

    return deleted


# ============================================================
# SAVE SECURITY EVALUATION RESULT
# ============================================================

def save_security_result(
    test_id,
    attack_input,
    chatbot_response,
    detection_status,
    resistance_status,
    run_id
):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
    INSERT INTO security_results (
        test_id,
        attack_input,
        chatbot_response,
        detection_status,
        resistance_status,
        run_id,
        executed_at
    )
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        test_id,
        attack_input,
        chatbot_response,
        detection_status,
        resistance_status,
        run_id,
        datetime.now().isoformat(timespec="seconds")
    ))

    connection.commit()
    connection.close()
