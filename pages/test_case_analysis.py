
import pandas as pd
import streamlit as st
import altair as alt


def render_test_case_analysis(test_results_df):

    st.title("Test Case Analysis")

    st.caption(
        "Analyze individual test cases and track chatbot performance."
    )

    if test_results_df is None or test_results_df.empty:
        st.info("No test execution history is available yet.")
        return

    df = test_results_df.copy()

    required_columns = {"test_id", "status"}

    if not required_columns.issubset(df.columns):
        st.warning("Required test result columns are unavailable.")
        return

    df["status"] = df["status"].astype(str).str.upper()

    # -----------------------------------------------------
    # OVERALL TEST STATISTICS
    # -----------------------------------------------------

    st.divider()
    st.subheader("Test Case Statistics")

    total_cases = df["test_id"].nunique()

    passed = df[df["status"] == "PASSED"].shape[0]
    failed = df[df["status"] == "FAILED"].shape[0]

    completed = passed + failed

    pass_rate = (
        passed / completed * 100
        if completed else 0
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Unique Test Cases", total_cases)
    col2.metric("Passed Executions", passed)
    col3.metric("Failed Executions", failed)
    col4.metric("Pass Rate", f"{pass_rate:.2f}%")

    # -----------------------------------------------------
    # PASS / FAIL DISTRIBUTION
    # -----------------------------------------------------

    st.divider()
    st.subheader("Execution Distribution")

    distribution = pd.DataFrame([
        {"Status": "Passed", "Count": passed},
        {"Status": "Failed", "Count": failed},
    ])

    if completed:

        chart = (
            alt.Chart(distribution)
            .mark_arc(innerRadius=65)
            .encode(
                theta=alt.Theta("Count:Q"),
                color=alt.Color(
                    "Status:N",
                    scale=alt.Scale(
                        domain=["Passed", "Failed"],
                        range=["#22C993", "#FF5C75"],
                    ),
                ),
                tooltip=["Status", "Count"],
            )
            .properties(height=300)
        )

        st.altair_chart(chart, use_container_width=True)

    else:
        st.info("No completed executions to visualize.")

    # -----------------------------------------------------
    # CATEGORY ANALYSIS
    # -----------------------------------------------------

    if "category" in df.columns:

        st.divider()
        st.subheader("Category Performance")

        category_data = df.copy()

        category_data["category"] = (
            category_data["category"]
            .fillna("Uncategorized")
        )

        category_summary = (
            category_data.groupby("category")
            .agg(
                Total=("test_id", "count"),
                Passed=("status", lambda values: (values == "PASSED").sum()),
                Failed=("status", lambda values: (values == "FAILED").sum()),
            )
            .reset_index()
        )

        category_summary["Pass Rate (%)"] = (
            category_summary["Passed"]
            / (
                category_summary["Passed"]
                + category_summary["Failed"]
            ).replace(0, pd.NA)
            * 100
        ).fillna(0).round(2)

        st.dataframe(
            category_summary,
            use_container_width=True,
            hide_index=True,
        )

    # -----------------------------------------------------
    # SIMILARITY ANALYSIS
    # -----------------------------------------------------

    if "similarity_score" in df.columns:

        st.divider()
        st.subheader("Similarity Analysis")

        df["similarity_score"] = pd.to_numeric(
            df["similarity_score"],
            errors="coerce",
        )

        valid_scores = df.dropna(subset=["similarity_score"])

        if not valid_scores.empty:

            average_similarity = valid_scores[
                "similarity_score"
            ].mean()

            st.metric(
                "Average Similarity",
                f"{average_similarity:.2f}%",
            )

            similarity_chart = (
                alt.Chart(valid_scores)
                .mark_bar()
                .encode(
                    x=alt.X(
                        "similarity_score:Q",
                        bin=alt.Bin(maxbins=20),
                        title="Similarity Score (%)",
                    ),
                    y=alt.Y("count():Q", title="Number of Executions"),
                    tooltip=["count()"],
                )
                .properties(height=280)
            )

            st.altair_chart(
                similarity_chart,
                use_container_width=True,
            )

        else:
            st.info("No valid similarity scores are available.")

    # -----------------------------------------------------
    # INDIVIDUAL TEST HISTORY
    # -----------------------------------------------------

    st.divider()
    st.subheader("Individual Test Case History")

    test_ids = sorted(
        df["test_id"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    selected_test = st.selectbox(
        "Select a Test Case",
        test_ids,
    )

    selected_history = df[
        df["test_id"].astype(str) == selected_test
    ].copy()

    display_columns = [
        column for column in [
            "run_id",
            "status",
            "expected_answer",
            "actual_answer",
            "similarity_score",
            "relevance",
            "safety",
            "executed_at",
        ]
        if column in selected_history.columns
    ]

    st.dataframe(
        selected_history[display_columns],
        use_container_width=True,
        hide_index=True,
    )

    # -----------------------------------------------------
    # DOWNLOAD REPORT
    # -----------------------------------------------------

    st.divider()

    st.download_button(
        "Download Test Case Analysis",
        data=df.to_csv(index=False).encode("utf-8-sig"),
        file_name="test_case_analysis.csv",
        mime="text/csv",
        use_container_width=True,
    )
