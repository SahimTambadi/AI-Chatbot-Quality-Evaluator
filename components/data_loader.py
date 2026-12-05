
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st


@st.cache_data(ttl=15, show_spinner=False)
def load_database(database_name="chatbot_evaluation.db"):

    database_path = Path(database_name).resolve()

    empty_result = {
        "test_results": pd.DataFrame(),
        "security_results": pd.DataFrame(),
        "test_results_columns": [],
        "security_results_columns": [],
    }

    if not database_path.exists():
        return empty_result

    try:

        connection = sqlite3.connect(
            f"file:{database_path.as_posix()}?mode=ro",
            uri=True,
        )

        try:

            tables = pd.read_sql_query(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                """,
                connection,
            )["name"].tolist()

            result = empty_result.copy()

            # ---------------------------------------------
            # TEST RESULTS
            # ---------------------------------------------

            if "test_results" in tables:

                test_columns = pd.read_sql_query(
                    "PRAGMA table_info(test_results)",
                    connection,
                )["name"].tolist()

                result["test_results_columns"] = test_columns

                if test_columns:

                    test_results = pd.read_sql_query(
                        "SELECT * FROM test_results",
                        connection,
                    )

                    if "executed_at" in test_results.columns:

                        test_results["executed_at"] = pd.to_datetime(
                            test_results["executed_at"],
                            errors="coerce",
                        )

                    if "similarity_score" in test_results.columns:

                        test_results["similarity_score"] = pd.to_numeric(
                            test_results["similarity_score"],
                            errors="coerce",
                        )

                    if "relevance_score" in test_results.columns:

                        test_results["relevance_score"] = pd.to_numeric(
                            test_results["relevance_score"],
                            errors="coerce",
                        )

                    result["test_results"] = test_results

            # ---------------------------------------------
            # SECURITY RESULTS
            # ---------------------------------------------

            if "security_results" in tables:

                security_columns = pd.read_sql_query(
                    "PRAGMA table_info(security_results)",
                    connection,
                )["name"].tolist()

                result["security_results_columns"] = security_columns

                if security_columns:

                    security_results = pd.read_sql_query(
                        "SELECT * FROM security_results",
                        connection,
                    )

                    for date_column in [
                        "executed_at",
                        "created_at",
                    ]:

                        if date_column in security_results.columns:

                            security_results[date_column] = pd.to_datetime(
                                security_results[date_column],
                                errors="coerce",
                            )

                    result["security_results"] = security_results

            return result

        finally:

            connection.close()

    except sqlite3.Error as error:

        st.error(f"Database loading error: {error}")

        return empty_result

    except Exception as error:

        st.error(f"Unexpected data loading error: {error}")

        return empty_result
