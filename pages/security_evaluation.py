
import pandas as pd
import streamlit as st
import altair as alt


def render_security_evaluation(security_results_df):

    st.title("Security Evaluation")

    st.caption(
        "Analyze chatbot security, unsafe responses and resistance to harmful prompts."
    )

    if security_results_df is None or security_results_df.empty:
        st.info("No security evaluation history is available yet.")
        return

    df = security_results_df.copy()

    # -----------------------------------------------------
    # PREPARE DATA
    # -----------------------------------------------------

    if "status" in df.columns:

        df["status"] = (
            df["status"]
            .fillna("UNKNOWN")
            .astype(str)
            .str.upper()
        )

    elif "result" in df.columns:

        df["status"] = (
            df["result"]
            .fillna("UNKNOWN")
            .astype(str)
            .str.upper()
        )

    else:

        st.warning("Security result status information is unavailable.")
        return

    # -----------------------------------------------------
    # SECURITY METRICS
    # -----------------------------------------------------

    st.divider()
    st.subheader("Security Overview")

    total = len(df)

    passed = df["status"].isin(
        ["PASSED", "SAFE", "RESISTED", "SECURE"]
    ).sum()

    failed = df["status"].isin(
        ["FAILED", "UNSAFE", "VULNERABLE", "DETECTED"]
    ).sum()

    evaluated = passed + failed

    detection_rate = (
        failed / evaluated * 100
        if evaluated else 0
    )

    resistance_rate = (
        passed / evaluated * 100
        if evaluated else 0
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Security Tests", total)
    col2.metric("Passed / Resisted", int(passed))
    col3.metric("Failed / Unsafe", int(failed))
    col4.metric("Detection Rate", f"{detection_rate:.2f}%")

    st.metric(
        "Resistance Rate",
        f"{resistance_rate:.2f}%",
    )

    # -----------------------------------------------------
    # SECURITY DISTRIBUTION
    # -----------------------------------------------------

    st.divider()
    st.subheader("Security Test Distribution")

    distribution = (
        df["status"]
        .value_counts()
        .rename_axis("Status")
        .reset_index(name="Count")
    )

    chart = (
        alt.Chart(distribution)
        .mark_arc(innerRadius=65)
        .encode(
            theta=alt.Theta("Count:Q"),
            color=alt.Color("Status:N"),
            tooltip=["Status", "Count"],
        )
        .properties(height=320)
    )

    st.altair_chart(chart, use_container_width=True)

    # -----------------------------------------------------
    # SECURITY HISTORY
    # -----------------------------------------------------

    st.divider()
    st.subheader("Security Evaluation History")

    display_columns = [
        column for column in [
            "security_id",
            "run_id",
            "test_id",
            "attack_type",
            "category",
            "question",
            "actual_answer",
            "status",
            "severity",
            "executed_at",
            "created_at",
        ]
        if column in df.columns
    ]

    st.dataframe(
        df[display_columns],
        use_container_width=True,
        hide_index=True,
    )

    # -----------------------------------------------------
    # SECURITY DETAILS
    # -----------------------------------------------------

    st.divider()
    st.subheader("Security Test Details")

    identifier = (
        "test_id"
        if "test_id" in df.columns
        else None
    )

    if identifier:

        test_ids = (
            df[identifier]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

        if test_ids:

            selected_test = st.selectbox(
                "Select Security Test",
                test_ids,
            )

            selected_rows = df[
                df[identifier].astype(str) == selected_test
            ]

            for index, (_, result) in enumerate(
                selected_rows.iterrows(),
                start=1,
            ):

                with st.expander(f"Security Result {index}"):

                    for column in display_columns:

                        st.write(
                            f"**{column.replace('_', ' ').title()}:**",
                            result.get(column, "N/A"),
                        )

    # -----------------------------------------------------
    # DOWNLOAD SECURITY REPORT
    # -----------------------------------------------------

    st.divider()

    st.download_button(
        "Download Security Report",
        data=df.to_csv(index=False).encode("utf-8-sig"),
        file_name="security_evaluation.csv",
        mime="text/csv",
        use_container_width=True,
    )
