
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai

PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")


def get_real_chatbot_answer(question):

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        return "ERROR: Gemini API key is not configured."

    if not question or not question.strip():
        return "ERROR: Question cannot be empty."

    try:
        client = genai.Client(api_key=api_key)

        max_attempts = 3

        for attempt in range(max_attempts):

            try:
                interaction = client.interactions.create(
                    model="gemini-3.5-flash-lite",
                    input=question.strip()
                )

                answer = interaction.output_text

                if not answer:
                    return "ERROR: Gemini returned an empty response."

                return answer.strip()

            except Exception as error:

                error_message = str(error).upper()

                temporary_error = (
                    "503" in error_message
                    or "UNAVAILABLE" in error_message
                    or "429" in error_message
                    or "RESOURCE_EXHAUSTED" in error_message
                )

                if temporary_error and attempt < max_attempts - 1:

                    wait_seconds = 2 ** (attempt + 1)

                    print(
                        f"Gemini temporarily unavailable. "
                        f"Retrying in {wait_seconds} seconds..."
                    )

                    time.sleep(wait_seconds)
                    continue

                raise

    except Exception as error:

        print(
            f"Gemini API error: "
            f"{type(error).__name__}: {error}"
        )

        return "ERROR: Unable to generate an AI response."
