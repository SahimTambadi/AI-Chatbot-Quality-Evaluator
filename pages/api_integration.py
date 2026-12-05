
import streamlit as st

from api_manager import generate_chatbot_answer


def render_api_integration():

    st.title("API Integration")

    st.caption(
        "Connect your own AI chatbot and evaluate its responses."
    )

    # -----------------------------------------------------
    # CONNECTION STATUS
    # -----------------------------------------------------

    if "connected_chatbot" not in st.session_state:
        st.session_state.connected_chatbot = None

    connected_chatbot = st.session_state.connected_chatbot

    if connected_chatbot:

        st.success(
            f"Connected to {connected_chatbot['provider']} "
            f"({connected_chatbot['model']})"
        )

        st.caption("Your connection is available for this session.")

        if st.button("Disconnect Chatbot"):
            st.session_state.connected_chatbot = None
            st.rerun()

    else:

        st.info(
            "Connect an AI provider to start using the evaluation platform."
        )

    st.divider()

    # -----------------------------------------------------
    # PROVIDER CONFIGURATION
    # -----------------------------------------------------

    st.subheader("Connect Your Chatbot")

    provider = st.selectbox(
        "Select AI Provider",
        ["OpenAI", "Google Gemini", "Custom API"],
        key="api_provider",
    )

    api_key = st.text_input(
        "API Key",
        type="password",
        placeholder="Enter your API key",
        key="api_key_input",
    )

    model_name = st.text_input(
        "Model Name",
        placeholder="Enter model name",
        key="api_model_input",
    )

    # -----------------------------------------------------
    # ENDPOINT CONFIGURATION
    # -----------------------------------------------------

    if provider == "Custom API":

        api_endpoint = st.text_input(
            "API Endpoint",
            placeholder="https://your-api-endpoint.com/v1/chat/completions",
            key="api_endpoint_input",
        )

        st.caption(
            "Supports OpenAI-compatible Chat Completions APIs."
        )

    elif provider == "OpenAI":

        api_endpoint = (
            "https://api.openai.com/v1/chat/completions"
        )

        st.caption(
            "Using the official OpenAI Chat Completions endpoint."
        )

    else:

        api_endpoint = None

        st.caption(
            "Using the Google Gemini Interactions API."
        )

    st.divider()

    # -----------------------------------------------------
    # TEST API CONNECTION
    # -----------------------------------------------------

    if st.button(
        "Test API Connection",
        type="primary",
        use_container_width=True,
        key="test_api_connection",
    ):

        if not api_key.strip():

            st.warning("Please enter your API key.")

        elif not model_name.strip():

            st.warning("Please enter your model name.")

        elif provider == "Custom API" and not api_endpoint.strip():

            st.warning("Please enter your custom API endpoint.")

        else:

            with st.spinner("Testing chatbot connection..."):

                test_response = generate_chatbot_answer(
                    provider=provider,
                    api_key=api_key.strip(),
                    model_name=model_name.strip(),
                    question="Hello! Please reply with a short greeting.",
                    endpoint=api_endpoint,
                )

            if test_response.startswith("ERROR:"):

                st.error("Connection failed.")

                st.warning(
                    "Please check your API key, model name, "
                    "endpoint and provider settings."
                )

                st.error(test_response)

            else:

                st.session_state.connected_chatbot = {
                    "provider": provider,
                    "api_key": api_key.strip(),
                    "model": model_name.strip(),
                    "endpoint": api_endpoint,
                }

                st.success("API connection successful!")

                st.session_state.selected_page = "Response Quality"

                st.rerun()

    # -----------------------------------------------------
    # CONNECTED CHATBOT DETAILS
    # -----------------------------------------------------

    connection = st.session_state.connected_chatbot

    if connection:

        st.divider()

        st.subheader("Connected Chatbot Details")

        col1, col2 = st.columns(2)

        with col1:
            st.metric("Provider", connection["provider"])

        with col2:
            st.metric("Model", connection["model"])

        st.caption(
            "API credentials are kept in the current Streamlit "
            "session and are not saved to the evaluation database."
        )
