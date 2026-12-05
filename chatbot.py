
from real_chatbot import get_real_chatbot_answer


def get_chatbot_answer(question):
    """
    Generate chatbot responses using the configured Gemini API.
    Used by the automated evaluation test suite.
    """

    return get_real_chatbot_answer(question)
