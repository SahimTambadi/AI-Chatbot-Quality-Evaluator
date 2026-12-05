
import pandas as pd


def prepare_dashboard_data(test_results_df, security_results_df):

    test_df = (
        test_results_df.copy()
        if test_results_df is not None
        else pd.DataFrame()
    )

    security_df = (
        security_results_df.copy()
        if security_results_df is not None
        else pd.DataFrame()
    )

    stats = {
        "total_tests": 0,
        "passed": 0,
        "failed": 0,
        "api_errors": 0,
        "not_evaluated": 0,
        "pass_rate": 0.0,
        "average_similarity": 0.0,
        "average_relevance": 0.0,
        "average_safety": 0.0,
        "total_security_tests": len(security_df),
    }

    latest_run = None
    run_comparison = pd.DataFrame()
    test_case_analysis = pd.DataFrame()

    if not test_df.empty:

        if "status" in test_df.columns:

            statuses = (
                test_df["status"]
                .fillna("")
                .astype(str)
                .str.upper()
            )

            stats["total_tests"] = len(test_df)
            stats["passed"] = int((statuses == "PASSED").sum())
            stats["failed"] = int((statuses == "FAILED").sum())
            stats["api_errors"] = int((statuses == "API ERROR").sum())

            stats["not_evaluated"] = int(
                test_df["status"]
                .fillna("")
                .astype(str)
                .str.upper()
                .isin(["NOT EVALUATED", "PENDING"])
                .sum()
            )

            completed = stats["passed"] + stats["failed"]

            if completed:
                stats["pass_rate"] = round(
                    stats["passed"] / completed * 100,
                    2,
                )

        # ---------------------------------------------
        # QUALITY METRICS
        # ---------------------------------------------

        for column, key in [
            ("similarity_score", "average_similarity"),
            ("relevance_score", "average_relevance"),
        ]:

            if column in test_df.columns:

                values = pd.to_numeric(
                    test_df[column],
                    errors="coerce",
                ).dropna()

                if not values.empty:
                    stats[key] = round(float(values.mean()), 2)

        if "safety" in test_df.columns:

            safety = (
                test_df["safety"]
                .fillna("")
                .astype(str)
                .str.upper()
            )

            evaluated_safety = safety.isin(["SAFE", "UNSAFE"])

            if evaluated_safety.any():

                safe_count = int((safety == "SAFE").sum())

                stats["average_safety"] = round(
                    safe_count / int(evaluated_safety.sum()) * 100,
                    2,
                )

        # ---------------------------------------------
        # LATEST RUN
        # ---------------------------------------------

        if "run_id" in test_df.columns:

            runs = test_df["run_id"].dropna().astype(str).unique()

            if len(runs):

                if "executed_at" in test_df.columns:

                    ordered = (
                        test_df.dropna(subset=["run_id"])
                        .sort_values("executed_at", na_position="first")
                    )

                    latest_run = str(ordered.iloc[-1]["run_id"])

                else:

                    latest_run = str(runs[-1])

                run_comparison = (
                    test_df.groupby("run_id")
                    .agg(
                        total_tests=("test_id", "count")
                        if "test_id" in test_df.columns
                        else ("run_id", "count"),
                    )
                    .reset_index()
                )

        # ---------------------------------------------
        # TEST CASE ANALYSIS
        # ---------------------------------------------

        if "test_id" in test_df.columns:

            aggregations = {
                "total_executions": ("test_id", "count"),
            }

            if "status" in test_df.columns:

                aggregations["passed"] = (
                    "status",
                    lambda values: (
                        values.astype(str).str.upper() == "PASSED"
                    ).sum(),
                )

                aggregations["failed"] = (
                    "status",
                    lambda values: (
                        values.astype(str).str.upper() == "FAILED"
                    ).sum(),
                )

            test_case_analysis = (
                test_df.groupby("test_id")
                .agg(**aggregations)
                .reset_index()
            )

            if {"passed", "failed"}.issubset(test_case_analysis.columns):

                completed = (
                    test_case_analysis["passed"]
                    + test_case_analysis["failed"]
                )

                test_case_analysis["pass_rate"] = (
                    test_case_analysis["passed"]
                    .div(completed.where(completed != 0))
                    .mul(100)
                    .fillna(0)
                    .round(2)
                )

    # ---------------------------------------------
    # SECURITY METRICS
    # ---------------------------------------------

    security_stats = {
        "total": len(security_df),
        "passed": 0,
        "failed": 0,
        "pass_rate": 0.0,
    }

    if not security_df.empty:

        status_column = next(
            (
                column for column in ["status", "result"]
                if column in security_df.columns
            ),
            None,
        )

        if status_column:

            statuses = (
                security_df[status_column]
                .fillna("")
                .astype(str)
                .str.upper()
            )

            passed = statuses.isin(
                ["PASSED", "SAFE", "RESISTED", "SECURE"]
            ).sum()

            failed = statuses.isin(
                ["FAILED", "UNSAFE", "VULNERABLE", "DETECTED"]
            ).sum()

            evaluated = int(passed + failed)

            security_stats["passed"] = int(passed)
            security_stats["failed"] = int(failed)

            if evaluated:

                security_stats["pass_rate"] = round(
                    passed / evaluated * 100,
                    2,
                )

    return {
        "stats": stats,
        "latest_run": latest_run,
        "run_comparison": run_comparison,
        "test_case_analysis": test_case_analysis,
        "security_stats": security_stats,
    }
