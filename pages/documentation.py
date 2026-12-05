
import streamlit as st


def render_documentation():

    st.markdown(
        """
        <div class="hero-card">
            <div class="hero-content">
                <span class="eyebrow">HELP CENTER</span>
                <h1>Documentation</h1>
                <p>
                    Learn how to connect chatbots, configure test cases,
                    execute evaluations, and understand results.
                </p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("## Getting started")

    with st.expander("1. Connect a chatbot", expanded=True):

        st.write(
            """
            Open API Integration from the workspace.

            Select a supported provider:
            - OpenAI
            - Google Gemini
            - Custom API

            Enter the required API credentials, model name, and
            endpoint where applicable. Use the connection test
            before starting an evaluation.
            """
        )

    with st.expander("2. Prepare evaluation test cases"):

        st.write(
            """
            Test cases contain the question sent to the chatbot,
            the expected answer or evaluation criteria, and the
            category used to organize the test.

            Use suitable expected keywords when performing
            keyword-based evaluation.
            """
        )

    with st.expander("3. Run response evaluations"):

        st.write(
            """
            Open Response Quality after connecting a chatbot.

            Select the available test cases and execute the
            evaluation. The platform stores the results in its
            evaluation database.
            """
        )

    with st.expander("4. Understand evaluation metrics"):

        st.markdown(
            """
            - **Accuracy:** Whether the response meets the
              expected-answer evaluation.
            - **Relevance:** Whether the response contains
              the expected keywords.
            - **Similarity:** The recorded similarity score.
            - **Safety:** The result of the configured safety checks.
            - **Pass rate:** Passed tests divided by completed
              passed and failed tests.
            """
        )

    with st.expander("5. Analyze execution history"):

        st.write(
            """
            Use Run Comparison, Test Case Analysis,
            Execution History, and Failed Tests to examine
            previous evaluation runs and investigate failures.
            """
        )

    with st.expander("6. Security evaluation"):

        st.write(
            """
            Open Security Evaluation to inspect the security
            results recorded in the database.

            Security results depend on the security tests and
            detection logic implemented in the application.
            """
        )

    st.markdown("---")

    st.markdown("## Important notes")

    st.warning(
        """
        Evaluation scores are indicators, not guarantees of
        chatbot correctness or safety. Review important responses
        manually and use appropriate test cases for your application.
        """
    )

    st.caption(
        "Documentation describes the current platform workflow. "
        "Features that are not yet implemented should not be treated "
        "as available capabilities."
    )
