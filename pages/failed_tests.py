
import pandas as pd
import streamlit as st
import altair as alt


def render_failed_tests(test_results_df):

    st.title("Failed Tests")

    st.caption(
        "Identify incorrect chatbot responses and investigate evaluation failures."
    )

    if test_results_df is None or test_results_df.empty:
        st.info("No test execution history is available yet.")
        return

    df = test_results_df.copy()

    if "status" not in df.columns:
        st.warning("Test status information is unavailable.")
        return

    df["status"] = (
        df["status"]
        .fillna("")
        .astype(str)
        .str.upper()
    )

    # -----------------------------------------------------
    # FILTER FAILED TESTS
    # -----------------------------------------------------

    failed_df = df[df["status"] == "FAILED"].copy()

    if failed_df.empty:
        st.success("No failed tests found in the available execution history.")
        return

    # -----------------------------------------------------
    # FAILURE METRICS
    # -----------------------------------------------------

    st.divider()
    st.subheader("Failure Overview")

    total = len(df)
    failed = len(failed_df)

    completed = df["status"].isin(["PASSED", "FAILED"]).sum()

    failure_rate = (
        failed / completed * 100
        if completed else 0
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Failed Executions", failed)
    col2.metric("Total Executions", total)
    col3.metric("Failure Rate", f"{failure_rate:.2f}%")

    # -----------------------------------------------------
    # SEVERITY FILTER
    # -----------------------------------------------------

    st.divider()
    st.subheader("Filter Failed Tests")

    if "severity" in failed_df.columns:

        severity_options = sorted(
            failed_df["severity"]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

        selected_severity = st.selectbox(
            "Filter by Severity",
            ["All Severities"] + severity_options,
        )

        if selected_severity != "All Severities":

            failed_df = failed_df[
                failed_df["severity"].astype(str) == selected_severity
            ]

    if "category" in failed_df.columns:

        category_options = sorted(
            failed_df["category"]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

        selected_category = st.selectbox(
            "Filter by Category",
            ["All Categories"] + category_options,
        )

        if selected_category != "All Categories":

            failed_df = failed_df[
                failed_df["category"].astype(str) == selected_category
            ]

    # -----------------------------------------------------
    # FAILURE CHART
    # -----------------------------------------------------

    if "category" in failed_df.columns and not failed_df.empty:

        st.divider()
        st.subheader("Failures by Category")

        category_counts = (
            failed_df.assign(
                category=failed_df["category"].fillna("Uncategorized")
            )
            .groupby("category")
            .size()
            .reset_index(name="Failures")
        )

        chart = (
            alt.Chart(category_counts)
            .mark_bar(cornerRadiusEnd=5)
            .encode(
                x=alt.X("Failures:Q", title="Failed Executions"),
                y=alt.Y(
                    "category:N",
                    sort="-x",
                    title="Category",
                ),
                tooltip=["category", "Failures"],
            )
            .properties(height=300)
        )

        st.altair_chart(chart, use_container_width=True)

    # -----------------------------------------------------
    # FAILED TEST TABLE
    # -----------------------------------------------------

    st.divider()
    st.subheader("Failed Test Records")

    display_columns = [
        column for column in [
            "result_id",
            "run_id",
            "test_id",
            "category",
            "severity",
            "expected_answer",
            "actual_answer",
            "similarity_score",
            "relevance",
            "safety",
            "evaluation_type",
            "evaluation_result",
            "executed_at",
        ]
        if column in failed_df.columns
    ]

    st.dataframe(
        failed_df[display_columns],
        use_container_width=True,
        hide_index=True,
    )

    # -----------------------------------------------------
    # FAILURE DETAILS
    # -----------------------------------------------------

    st.divider()
    st.subheader("Investigate a Failed Test")

    if "test_id" in failed_df.columns:

        test_ids = (
            failed_df["test_id"]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

        if test_ids:

            selected_test = st.selectbox(
                "Select Failed Test",
                test_ids,
            )

            selected_rows = failed_df[
                failed_df["test_id"].astype(str) == selected_test
            ]

            for index, (_, result) in enumerate(
                selected_rows.iterrows(),
                start=1,
            ):

                with st.expander(
                    f"Failure {index} — {result.get('run_id', 'Unknown Run')}"
                ):

                    st.markdown("**Expected Answer**")
                    st.write(result.get("expected_answer", "N/A"))

                    st.markdown("**Actual Chatbot Response**")
                    st.write(result.get("actual_answer", "N/A"))

                    st.write(
                        "**Category:**",
                        result.get("category", "N/A"),
                    )

                    st.write(
                        "**Severity:**",
                        result.get("severity", "N/A"),
                    )

                    st.write(
                        "**Evaluation Type:**",
                        result.get("evaluation_type", "N/A"),
                    )

                    st.write(
                        "**Evaluation Result:**",
                        result.get("evaluation_result", "N/A"),
                    )

                    st.write(
                        "**Similarity Score:**",
                        result.get("similarity_score", "N/A"),
                    )

    # -----------------------------------------------------
    # DOWNLOAD FAILED TESTS
    # -----------------------------------------------------

    st.divider()

    st.download_button(
        "Download Failed Tests",
        data=failed_df.to_csv(index=False).encode("utf-8-sig"),
        file_name="failed_tests.csv",
        mime="text/csv",
        use_container_width=True,
    )
