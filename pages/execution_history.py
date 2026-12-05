
import pandas as pd
import streamlit as st


def render_execution_history(test_results_df):

    st.title("Execution History")

    st.caption(
        "View, filter and download your chatbot evaluation history."
    )

    if test_results_df is None or test_results_df.empty:
        st.info("No execution history is available yet.")
        return

    df = test_results_df.copy()

    # -----------------------------------------------------
    # PREPARE DATA
    # -----------------------------------------------------

    if "executed_at" in df.columns:

        df["executed_at"] = pd.to_datetime(
            df["executed_at"],
            errors="coerce",
        )

    if "status" in df.columns:

        df["status"] = (
            df["status"]
            .fillna("UNKNOWN")
            .astype(str)
            .str.upper()
        )

    # -----------------------------------------------------
    # FILTERS
    # -----------------------------------------------------

    st.divider()
    st.subheader("Filter Executions")

    col1, col2 = st.columns(2)

    with col1:

        if "run_id" in df.columns:

            run_options = sorted(
                df["run_id"]
                .dropna()
                .astype(str)
                .unique()
                .tolist(),
                reverse=True,
            )

            selected_run = st.selectbox(
                "Filter by Run ID",
                ["All Runs"] + run_options,
            )

        else:
            selected_run = "All Runs"

    with col2:

        if "status" in df.columns:

            status_options = sorted(
                df["status"].dropna().unique().tolist()
            )

            selected_status = st.selectbox(
                "Filter by Status",
                ["All Statuses"] + status_options,
            )

        else:
            selected_status = "All Statuses"

    filtered_df = df.copy()

    if selected_run != "All Runs":

        filtered_df = filtered_df[
            filtered_df["run_id"].astype(str) == selected_run
        ]

    if selected_status != "All Statuses":

        filtered_df = filtered_df[
            filtered_df["status"] == selected_status
        ]

    # -----------------------------------------------------
    # DATE FILTER
    # -----------------------------------------------------

    if (
        "executed_at" in filtered_df.columns
        and filtered_df["executed_at"].notna().any()
    ):

        valid_dates = filtered_df["executed_at"].dropna()

        min_date = valid_dates.min().date()
        max_date = valid_dates.max().date()

        date_range = st.date_input(
            "Filter by Execution Date",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
        )

        if isinstance(date_range, tuple) and len(date_range) == 2:

            start_date, end_date = date_range

            filtered_df = filtered_df[
                filtered_df["executed_at"].dt.date.between(
                    start_date,
                    end_date,
                )
            ]

    # -----------------------------------------------------
    # EXECUTION METRICS
    # -----------------------------------------------------

    st.divider()
    st.subheader("Execution Summary")

    total = len(filtered_df)

    passed = (
        filtered_df["status"].eq("PASSED").sum()
        if "status" in filtered_df.columns else 0
    )

    failed = (
        filtered_df["status"].eq("FAILED").sum()
        if "status" in filtered_df.columns else 0
    )

    api_errors = (
        filtered_df["status"].eq("API ERROR").sum()
        if "status" in filtered_df.columns else 0
    )

    columns = st.columns(4)

    columns[0].metric("Total Executions", total)
    columns[1].metric("Passed", int(passed))
    columns[2].metric("Failed", int(failed))
    columns[3].metric("API Errors", int(api_errors))

    # -----------------------------------------------------
    # EXECUTION TABLE
    # -----------------------------------------------------

    st.divider()
    st.subheader("Execution Records")

    if filtered_df.empty:

        st.info("No records match the selected filters.")

    else:

        display_columns = [
            column for column in [
                "result_id",
                "run_id",
                "test_id",
                "category",
                "status",
                "evaluation_type",
                "evaluation_result",
                "similarity_score",
                "executed_at",
            ]
            if column in filtered_df.columns
        ]

        st.dataframe(
            filtered_df[display_columns],
            use_container_width=True,
            hide_index=True,
        )

    # -----------------------------------------------------
    # DOWNLOAD
    # -----------------------------------------------------

    st.divider()

    st.download_button(
        "Download Execution History",
        data=filtered_df.to_csv(index=False).encode("utf-8-sig"),
        file_name="execution_history.csv",
        mime="text/csv",
        use_container_width=True,
    )
