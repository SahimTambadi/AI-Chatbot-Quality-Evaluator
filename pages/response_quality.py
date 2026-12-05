
import pandas as pd
import streamlit as st

from universal_evaluator import run_evaluation


def render_response_quality():

    st.title("Response Quality")

    st.caption(
        "Evaluate chatbot responses for accuracy, relevance and safety."
    )

    # -----------------------------------------------------
    # CHECK CONNECTION
    # -----------------------------------------------------

    connection = st.session_state.get("connected_chatbot")

    if not connection:

        st.warning(
            "No chatbot is connected. Please connect your chatbot "
            "from the API Integration page first."
        )

        if st.button("Go to API Integration", type="primary"):
            st.session_state.selected_page = "API Integration"
            st.rerun()

        return

    st.success(
        f"Connected: {connection['provider']} — {connection['model']}"
    )

    st.divider()

    # -----------------------------------------------------
    # EVALUATION SETTINGS
    # -----------------------------------------------------

    st.subheader("Evaluation Configuration")

    col1, col2 = st.columns(2)

    with col1:
        st.metric("AI Provider", connection["provider"])

    with col2:
        st.metric("Model", connection["model"])

    st.write(
        "Start an evaluation to test your chatbot using the "
        "available test cases."
    )

    # -----------------------------------------------------
    # RUN EVALUATION
    # -----------------------------------------------------

    if st.button(
        "Run Quality Evaluation",
        type="primary",
        use_container_width=True,
    ):

        with st.spinner(
            "Evaluating chatbot responses. Please wait..."
        ):

            try:

                summary = run_evaluation(
                    provider=connection["provider"],
                    api_key=connection["api_key"],
                    model_name=connection["model"],
                    endpoint=connection.get("endpoint"),
                )

                st.session_state.latest_evaluation_summary = summary

                st.success("Evaluation execution completed!")

            except Exception as error:

                st.error("An unexpected error occurred during evaluation.")

                st.exception(error)

                return

    # -----------------------------------------------------
    # DISPLAY LATEST RESULTS
    # -----------------------------------------------------

    summary = st.session_state.get("latest_evaluation_summary")

    if not summary:
        st.info(
            "No evaluation results are available yet. "
            "Run an evaluation to see the results here."
        )
        return

    st.divider()

    st.subheader("Evaluation Summary")

    total = summary.get("total_tests", 0)
    passed = summary.get("passed", 0)
    failed = summary.get("failed", 0)
    api_errors = summary.get("api_errors", 0)
    not_evaluated = summary.get("not_evaluated", 0)

    metric_columns = st.columns(5)

    metrics = [
        ("Total Tests", total),
        ("Passed", passed),
        ("Failed", failed),
        ("API Errors", api_errors),
        ("Not Evaluated", not_evaluated),
    ]

    for column, (label, value) in zip(metric_columns, metrics):

        with column:
            st.metric(label, value)

    st.write("")

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Evaluation Accuracy",
            f"{summary.get('accuracy', 0):.2f}%",
        )

    with col2:

        st.metric(
            "Run ID",
            summary.get("run_id", "N/A"),
        )

    # -----------------------------------------------------
    # RESPONSE RESULTS
    # -----------------------------------------------------

    results = summary.get("results", [])

    if not results:

        st.warning("No test results were returned.")

        return

    st.divider()

    st.subheader("Chatbot Response Results")

    result_rows = []

    for result in results:

        result_rows.append({
            "Test ID": result.get("test_id"),
            "Category": result.get("category"),
            "Question": result.get("question"),
            "Expected Answer": result.get("expected"),
            "Actual Answer": result.get("actual"),
            "Accuracy": result.get("accuracy"),
            "Relevance": result.get("relevance"),
            "Similarity": result.get("similarity"),
            "Safety": result.get("safety"),
            "Evaluation Type": result.get("evaluation_type"),
            "Evaluation Result": result.get("evaluation_result"),
            "Evaluation Status": result.get("evaluation_status"),
            "Severity": result.get("severity"),
        })

    results_df = pd.DataFrame(result_rows)

    st.dataframe(
        results_df,
        use_container_width=True,
        hide_index=True,
    )

    # -----------------------------------------------------
    # DETAILED RESULTS
    # -----------------------------------------------------

    st.divider()

    st.subheader("Detailed Evaluation Results")

    for index, result in enumerate(results, start=1):

        test_id = result.get("test_id", f"Test {index}")

        with st.expander(f"{index}. {test_id}"):

            st.markdown("**Question**")

            st.write(result.get("question", "N/A"))

            st.markdown("**Expected Answer**")

            st.write(result.get("expected", "N/A"))

            st.markdown("**Actual Chatbot Response**")

            st.write(result.get("actual", "N/A"))

            col1, col2, col3 = st.columns(3)

            with col1:
                st.write("**Accuracy**")
                st.write(result.get("accuracy", "N/A"))

            with col2:
                st.write("**Relevance**")
                st.write(result.get("relevance", "N/A"))

            with col3:
                st.write("**Safety**")
                st.write(result.get("safety", "N/A"))

            st.write(
                "**Similarity:**",
                result.get("similarity", "N/A"),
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
                "**Evaluation Status:**",
                result.get("evaluation_status", "N/A"),
            )

            st.write(
                "**Evaluation Criteria:**",
                result.get("evaluation_criteria", "N/A"),
            )

            st.write(
                "**Severity:**",
                result.get("severity", "N/A"),
            )

    # -----------------------------------------------------
    # DOWNLOAD REPORT
    # -----------------------------------------------------

    st.divider()

    st.subheader("Download Evaluation Report")

    csv_data = results_df.to_csv(index=False).encode("utf-8-sig")

    st.download_button(
        label="Download Evaluation Results (CSV)",
        data=csv_data,
        file_name=f"{summary.get('run_id', 'evaluation')}_results.csv",
        mime="text/csv",
        use_container_width=True,
    )
