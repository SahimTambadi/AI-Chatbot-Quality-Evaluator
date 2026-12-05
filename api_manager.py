
import requests
from google import genai


# =========================================================
# 1. COMMON RESPONSE HANDLER
# =========================================================

def format_error(message):
    return f"ERROR: {message}"


def extract_api_error(response):
    """Extract API error details safely."""

    try:
        data = response.json()
        error_data = data.get("error", {})

        if not isinstance(error_data, dict):
            error_data = {}

        message = error_data.get(
            "message",
            "No detailed error message returned."
        )

        code = (
            error_data.get("code")
            or error_data.get("type")
            or "unknown"
        )

        return str(code), str(message)

    except (ValueError, AttributeError):
        return "unknown", "Unable to read API error response."


# =========================================================
# 2. GEMINI API
# =========================================================


def generate_gemini_answer(api_key, model_name, question):

    if not api_key or not api_key.strip():
        return format_error("Gemini API key is required.")

    if not model_name or not model_name.strip():
        return format_error("Gemini model name is required.")

    if not question or not question.strip():
        return format_error("Question cannot be empty.")

    try:

        client = genai.Client(
            api_key=api_key.strip()
        )

        interaction = client.interactions.create(
            model=model_name.strip(),
            input=question.strip()
        )

        answer = interaction.output_text

        if not answer or not answer.strip():
            return format_error(
                "Gemini returned an empty response."
            )

        return answer.strip()

    except Exception as error:

        error_message = str(error).replace(
            api_key,
            "[REDACTED]"
        )

        print(
            f"Gemini API error: "
            f"{type(error).__name__}: {error_message}"
        )

        return format_error(
            f"Gemini API error: "
            f"{type(error).__name__}: {error_message}"
        )

# =========================================================
# 3. OPENAI-COMPATIBLE API
# =========================================================

def generate_openai_compatible_answer(
    api_key,
    model_name,
    question,
    endpoint="https://api.openai.com/v1/chat/completions"
):

    if not api_key or not api_key.strip():
        return format_error("API key is required.")

    if not model_name or not model_name.strip():
        return format_error("Model name is required.")

    if not question or not question.strip():
        return format_error("Question cannot be empty.")

    if not endpoint or not endpoint.strip():
        return format_error("API endpoint is required.")

    api_key = api_key.strip()

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model_name.strip(),
        "messages": [
            {
                "role": "user",
                "content": question.strip()
            }
        ],
        "temperature": 0.2
    }

    try:

        response = requests.post(
            endpoint.strip(),
            headers=headers,
            json=payload,
            timeout=60
        )

        response.raise_for_status()

        data = response.json()

        answer = data["choices"][0]["message"]["content"]

        if isinstance(answer, list):

            answer = "".join(
                item.get("text", "")
                for item in answer
                if isinstance(item, dict)
            )

        if not isinstance(answer, str) or not answer.strip():

            return format_error(
                "API returned an empty or unsupported response."
            )

        return answer.strip()

    # -----------------------------------------------------
    # HTTP ERRORS
    # -----------------------------------------------------

    except requests.exceptions.HTTPError as error:

        response = error.response

        status = (
            response.status_code
            if response is not None
            else "unknown"
        )

        code, message = (
            extract_api_error(response)
            if response is not None
            else ("unknown", "No detailed error returned.")
        )

        print("API HTTP STATUS:", status)
        print("API ERROR CODE:", code)
        print("API ERROR MESSAGE:", message)

        error_details = f"{code}: {message}".lower()

        if status == 401:

            return format_error(
                f"Authentication failed. "
                f"Code: {code}. Details: {message}"
            )

        elif status == 403:

            return format_error(
                f"Access denied. Code: {code}. "
                f"Details: {message}"
            )

        elif status == 404:

            return format_error(
                f"Model or endpoint not found. "
                f"Code: {code}. Details: {message}"
            )

        elif status == 429:

            if any(term in error_details for term in [
                "insufficient_quota",
                "quota",
                "billing",
                "credit_balance"
            ]):

                return format_error(
                    f"API quota or billing limit reached. "
                    f"Details: {code}: {message}"
                )

            return format_error(
                f"API rate limit reached. "
                f"Details: {code}: {message}"
            )

        elif status >= 500:

            return format_error(
                f"API server error ({status}). Please try again later."
            )

        return format_error(
            f"HTTP {status}. Code: {code}. Details: {message}"
        )

    # -----------------------------------------------------
    # CONNECTION ERRORS
    # -----------------------------------------------------

    except requests.exceptions.Timeout:

        return format_error(
            "API request timed out. Please try again."
        )

    except requests.exceptions.ConnectionError:

        return format_error(
            "Unable to connect to the API server. "
            "Check your internet connection and endpoint."
        )

    except requests.exceptions.RequestException as error:

        print(
            f"API request error: {type(error).__name__}"
        )

        return format_error(
            "Network error while communicating with the API."
        )

    # -----------------------------------------------------
    # RESPONSE ERRORS
    # -----------------------------------------------------

    except (ValueError, KeyError, IndexError, TypeError) as error:

        print(
            f"API response error: {type(error).__name__}: {error}"
        )

        return format_error(
            "Unable to process the API response."
        )


# =========================================================
# 4. PROVIDER ROUTER
# =========================================================

def generate_chatbot_answer(
    provider,
    api_key,
    model_name,
    question,
    endpoint=None
):

    if not isinstance(provider, str):
        return format_error("Invalid AI provider.")

    provider = provider.strip().lower()

    if provider in ("google gemini", "gemini"):

        return generate_gemini_answer(
            api_key,
            model_name,
            question
        )

    elif provider == "openai":

        return generate_openai_compatible_answer(
            api_key,
            model_name,
            question,
            endpoint or "https://api.openai.com/v1/chat/completions"
        )

    elif provider == "custom api":

        if not endpoint:
            return format_error(
                "Custom API endpoint is required."
            )

        return generate_openai_compatible_answer(
            api_key,
            model_name,
            question,
            endpoint
        )

    return format_error("Unsupported API provider.")
