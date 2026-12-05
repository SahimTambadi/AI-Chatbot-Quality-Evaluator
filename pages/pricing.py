
import streamlit as st


def render_pricing():

    st.markdown(
        """
        <div class="hero-card">
            <div class="hero-content">
                <span class="eyebrow">SIMPLE AND FLEXIBLE</span>
                <h1>Pricing</h1>
                <p>
                    Explore the platform's evaluation capabilities
                    and choose an approach that fits your testing needs.
                </p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("## Platform access")

    columns = st.columns(2)

    with columns[0]:

        st.markdown(
            """
            <div class="feature-card">
                <div class="feature-icon">◇</div>
                <h3>Evaluation Workspace</h3>
                <h2>Local Setup</h2>
                <p>
                    Run the platform in your local Python environment
                    and manage your own evaluation database.
                </p>
                <ul>
                    <li>Chatbot API integration</li>
                    <li>Response quality evaluation</li>
                    <li>Test execution history</li>
                    <li>Evaluation reports</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with columns[1]:

        st.markdown(
            """
            <div class="feature-card">
                <div class="feature-icon">✦</div>
                <h3>Flexible Testing</h3>
                <h2>Configurable</h2>
                <p>
                    Adapt evaluation workflows to different chatbot
                    systems and testing requirements.
                </p>
                <ul>
                    <li>Custom chatbot endpoints</li>
                    <li>Configurable test cases</li>
                    <li>Multiple evaluation criteria</li>
                    <li>Exportable results</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("---")

    st.info(
        """
        No subscription prices or paid plans are currently configured
        in this application. API providers may charge separately for
        their services, depending on their pricing and usage policies.
        """
    )
