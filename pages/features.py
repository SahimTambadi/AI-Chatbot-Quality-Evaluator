
import streamlit as st


def render_features():

    st.markdown(
        """
        <div class="hero-card">
            <div class="hero-content">
                <span class="eyebrow">PLATFORM CAPABILITIES</span>
                <h1>Features</h1>
                <p>
                    Tools to evaluate chatbot responses, understand
                    performance, and improve reliability.
                </p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("## Evaluation capabilities")

    features = [
        (
            "API Integration",
            "Connect chatbots through supported providers, "
            "including OpenAI-compatible APIs and Google Gemini.",
            "🔌",
        ),
        (
            "Response Quality",
            "Evaluate chatbot answers using accuracy, relevance, "
            "similarity, and safety measurements.",
            "✦",
        ),
        (
            "Run Comparison",
            "Compare different evaluation runs to identify "
            "changes in chatbot performance.",
            "⇄",
        ),
        (
            "Test Case Analysis",
            "Review test-case performance and identify "
            "frequently failing cases.",
            "▤",
        ),
        (
            "Execution History",
            "Track previous evaluation executions and inspect "
            "their recorded results.",
            "◷",
        ),
        (
            "Failed Test Analysis",
            "Investigate failed test cases and understand "
            "where chatbot responses need improvement.",
            "⚠",
        ),
        (
            "Security Evaluation",
            "Review security evaluation results and monitor "
            "recorded security testing activity.",
            "⬡",
        ),
        (
            "Reporting",
            "View evaluation summaries and export available "
            "results for further analysis.",
            "▧",
        ),
    ]

    for start in range(0, len(features), 2):

        columns = st.columns(2)

        for column, feature in zip(
            columns,
            features[start:start + 2],
        ):

            title, description, symbol = feature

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

    st.markdown("## Flexible evaluation workflow")

    st.write(
        """
        The platform is designed to support different chatbot
        providers, configurable test cases, and multiple evaluation
        approaches. Evaluation results depend on the selected
        criteria and the capabilities enabled in the platform.
        """
    )
