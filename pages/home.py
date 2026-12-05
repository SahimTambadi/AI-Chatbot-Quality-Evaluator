
import streamlit as st


def render_home():

    st.markdown(
        """
        <section class="hero-card">
            <div class="hero-content">
                <span class="eyebrow">AI CHATBOT QUALITY PLATFORM</span>

                <h1>
                    Evaluate. Analyze.<br>
                    Improve Every Response.
                </h1>

                <p>
                    A unified platform to evaluate chatbot responses,
                    measure quality, identify failures, and assess
                    security across different chatbot systems.
                </p>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(" ")

    st.markdown("## Smarter chatbot evaluation")

    st.write(
        """
        Evaluate chatbot performance using configurable test cases,
        response quality metrics, execution history, and security
        assessments.
        """
    )

    feature_columns = st.columns(3)

    features = [
        (
            "Response Quality",
            "Evaluate accuracy, relevance, similarity, and safety.",
            "✦",
        ),
        (
            "Run Comparison",
            "Compare evaluation runs and monitor performance changes.",
            "⇄",
        ),
        (
            "Security Evaluation",
            "Review chatbot security testing and recorded results.",
            "⬡",
        ),
    ]

    for column, (title, description, symbol) in zip(
        feature_columns,
        features,
    ):

        with column:

            st.markdown(
                f"""
                <div class="feature-card">
                    <div class="feature-icon">{symbol}</div>
                    <h3>{title}</h3>
                    <p>{description}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("---")

    st.markdown("## How it works")

    workflow_columns = st.columns(4)

    workflow = [
        ("01", "Connect", "Connect your chatbot API."),
        ("02", "Configure", "Prepare your evaluation test cases."),
        ("03", "Evaluate", "Run tests against chatbot responses."),
        ("04", "Analyze", "Review results and improve quality."),
    ]

    for column, (number, title, description) in zip(
        workflow_columns,
        workflow,
    ):

        with column:

            st.markdown(
                f"""
                <div class="workflow-card">
                    <span class="workflow-number">{number}</span>
                    <h3>{title}</h3>
                    <p>{description}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("---")

    st.markdown("### Built for flexible chatbot testing")

    st.write(
        """
        Evaluate different chatbot providers and use your own test
        cases to assess responses across different categories and
        evaluation criteria.
        """
    )
