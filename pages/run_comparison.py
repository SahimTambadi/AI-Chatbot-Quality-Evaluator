
import pandas as pd
import streamlit as st
import altair as alt


def render_run_comparison(test_results_df):

    st.title("Run Comparison")

    st.caption(
        "Compare chatbot evaluation runs and track performance changes."
    )

    if test_results_df is None or test_results_df.empty:

        st.info("No evaluation history is available yet.")

        return

    if "run_id" not in test_results_df.columns:

        st.warning("Run ID information is unavailable.")

        return

    runs = (
        test_results_df["run_id"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    if len(runs) < 2:

        st.info(
            "At least two completed evaluation runs are required "
            "to compare performance."
        )

        return

    runs = sorted(runs, reverse=True)

    st.divider()

    # -----------------------------------------------------
    # SELECT RUNS
    # -----------------------------------------------------

    st.subheader("Select Evaluation Runs")

    col1, col2 = st.columns(2)

    with col1:

        baseline_run = st.selectbox(
            "Baseline Run",
            runs,
            index=1 if len(runs) > 1 else 0,
            key="comparison_baseline",
        )

    with col2:

        comparison_options = [
            run for run in runs
            if run != baseline_run
        ]

        comparison_run = st.selectbox(
            "Comparison Run",
            comparison_options,
            key="comparison_latest",
        )

    if baseline_run == comparison_run:

        st.warning("Please select two different evaluation runs.")

        return

    # -----------------------------------------------------
    # FILTER RUN DATA
    # -----------------------------------------------------

    baseline_df = test_results_df[
        test_results_df["run_id"].astype(str) == baseline_run
    ].copy()

    comparison_df = test_results_df[
        test_results_df["run_id"].astype(str) == comparison_run
    ].copy()

    if baseline_df.empty or comparison_df.empty:

        st.warning("The selected runs do not contain comparable data.")

        return

    # -----------------------------------------------------
    # CALCULATE METRICS
    # -----------------------------------------------------

    def calculate_metrics(data):

        total = len(data)

        passed = (
            data["status"]
            .astype(str)
            .str.upper()
            .eq("PASSED")
            .sum()
        )

        failed = (
            data["status"]
            .astype(str)
            .str.upper()
            .eq("FAILED")
            .sum()
        )

        completed = passed + failed

        pass_rate = (
            passed / completed * 100
            if completed
            else 0
        )

        similarity = (
            pd.to_numeric(
                data["similarity_score"],
                errors="coerce",
            ).mean()
            if "similarity_score" in data.columns
            else None
        )

        return {
            "total": total,
            "passed": int(passed),
            "failed": int(failed),
            "pass_rate": round(pass_rate, 2),
            "similarity": (
                round(float(similarity), 2)
                if pd.notna(similarity)
                else None
            ),
        }

    baseline = calculate_metrics(baseline_df)

    comparison = calculate_metrics(comparison_df)

    # -----------------------------------------------------
    # METRIC COMPARISON
    # -----------------------------------------------------

    st.divider()

    st.subheader("Performance Comparison")

    metric_data = [
        ("Pass Rate", baseline["pass_rate"], comparison["pass_rate"]),
        ("Failed Tests", baseline["failed"], comparison["failed"]),
        ("Similarity", baseline["similarity"], comparison["similarity"]),
        ("Total Tests", baseline["total"], comparison["total"]),
    ]

    metric_columns = st.columns(4)

    for column, (label, old_value, new_value) in zip(
        metric_columns,
        metric_data,
    ):

        with column:

            st.markdown(f"**{label}**")

            st.metric(
                label=label,
                value=(
                    f"{new_value:.2f}%"
                    if label in ("Pass Rate", "Similarity")
                    and new_value is not None
                    else (
                        new_value
                        if new_value is not None
                        else "N/A"
                    )
                ),
                delta=(
                    round(new_value - old_value, 2)
                    if old_value is not None
                    and new_value is not None
                    else None
                ),
                delta_color=(
                    "inverse"
                    if label == "Failed Tests"
                    else "normal"
                ),
            )

    # -----------------------------------------------------
    # COMPARISON CHART
    # -----------------------------------------------------

    st.divider()

    st.subheader("Run Performance Chart")

    chart_data = pd.DataFrame([
        {
            "Run": "Baseline",
            "Metric": "Pass Rate",
            "Value": baseline["pass_rate"],
        },
        {
            "Run": "Comparison",
            "Metric": "Pass Rate",
            "Value": comparison["pass_rate"],
        },
        {
            "Run": "Baseline",
            "Metric": "Failed Tests",
            "Value": baseline["failed"],
        },
        {
            "Run": "Comparison",
            "Metric": "Failed Tests",
            "Value": comparison["failed"],
        },
    ])

    chart = (
        alt.Chart(chart_data)
        .mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
        .encode(
            x=alt.X("Metric:N", title=None),
            y=alt.Y("Value:Q", title="Value"),
            color=alt.Color(
                "Run:N",
                scale=alt.Scale(
                    domain=["Baseline", "Comparison"],
                    range=["#7857FF", "#3985FF"],
                ),
            ),
            xOffset="Run:N",
            tooltip=["Run", "Metric", "Value"],
        )
        .properties(height=320)
    )

    st.altair_chart(chart, use_container_width=True)

    # -----------------------------------------------------
    # TEST-BY-TEST COMPARISON
    # -----------------------------------------------------

    st.divider()

    st.subheader("Test-by-Test Changes")

    if "test_id" not in baseline_df.columns or "test_id" not in comparison_df.columns:

        st.warning("Test IDs are unavailable for individual comparison.")

    else:

        baseline_tests = baseline_df[
            ["test_id", "status"]
        ].rename(
            columns={"status": "Baseline Status"}
        )

        comparison_tests = comparison_df[
            ["test_id", "status"]
        ].rename(
            columns={"status": "Comparison Status"}
        )

        merged = pd.merge(
            baseline_tests,
            comparison_tests,
            on="test_id",
            how="outer",
        )

        merged["Change"] = "Unchanged"

        merged.loc[
            merged["Baseline Status"].isna(),
            "Change",
        ] = "New Test"

        merged.loc[
            merged["Comparison Status"].isna(),
            "Change",
        ] = "Missing in Comparison"

        valid = (
            merged["Baseline Status"].notna()
            & merged["Comparison Status"].notna()
        )

        merged.loc[
            valid
            & (
                merged["Baseline Status"].astype(str).str.upper()
                != merged["Comparison Status"].astype(str).str.upper()
            ),
            "Change",
        ] = "Status Changed"

        st.dataframe(
            merged,
            use_container_width=True,
            hide_index=True,
        )

    # -----------------------------------------------------
    # RUN SUMMARY
    # -----------------------------------------------------

    st.divider()

    st.subheader("Run Summary")

    summary_df = pd.DataFrame([
        {
            "Metric": "Total Tests",
            "Baseline": baseline["total"],
            "Comparison": comparison["total"],
        },
        {
            "Metric": "Passed",
            "Baseline": baseline["passed"],
            "Comparison": comparison["passed"],
        },
        {
            "Metric": "Failed",
            "Baseline": baseline["failed"],
            "Comparison": comparison["failed"],
        },
        {
            "Metric": "Pass Rate (%)",
            "Baseline": baseline["pass_rate"],
            "Comparison": comparison["pass_rate"],
        },
        {
            "Metric": "Similarity (%)",
            "Baseline": baseline["similarity"],
            "Comparison": comparison["similarity"],
        },
    ])

    st.dataframe(
        summary_df,
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        "Download Comparison Report",
        data=summary_df.to_csv(index=False).encode("utf-8-sig"),
        file_name="run_comparison.csv",
        mime="text/csv",
        use_container_width=True,
    )
