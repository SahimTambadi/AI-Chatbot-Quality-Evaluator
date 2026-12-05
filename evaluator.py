
import re
import unicodedata
from difflib import SequenceMatcher


def normalize_answer(answer):
    answer = str(answer or "").lower().strip()

    # Normalize Unicode characters into a consistent form.
    answer = unicodedata.normalize("NFKC", answer)

    # Convert common chemical subscripts into normal digits.
    answer = answer.translate(str.maketrans({
        "₀": "0",
        "₁": "1",
        "₂": "2",
        "₃": "3",
        "₄": "4",
        "₅": "5",
        "₆": "6",
        "₇": "7",
        "₈": "8",
        "₉": "9",
    }))

    # Normalize punctuation and whitespace.
    answer = re.sub(r"[^\w\s]", "", answer)
    answer = re.sub(r"\s+", " ", answer)

    return answer


def evaluate_answer(expected, actual):

    expected = normalize_answer(expected)
    actual = normalize_answer(actual)

    # Exact match
    if expected == actual:
        return "PASSED"

    # Basic negation check
    negation_patterns = [
        rf"\b{re.escape(expected)}\s+(?:is|are|was|were)\s+(?:not|never)\b",
        rf"\b(?:is|are|was|were)\s+(?:not|never)\s+{re.escape(expected)}\b"
    ]

    for pattern in negation_patterns:
        if re.search(pattern, actual):
            return "FAILED"

    # Expected answer appears in actual answer
    if expected in actual:
        return "PASSED"

    # Calculate similarity
    similarity = SequenceMatcher(
        None,
        expected,
        actual
    ).ratio()

    if similarity >= 0.80:
        return "PASSED"

    return "FAILED"



def get_similarity_score(expected, actual):

    expected = normalize_answer(expected)
    actual = normalize_answer(actual)

    expected_words = set(expected.split())
    actual_words = set(actual.split())

    if not expected_words:
        return 100.0 if not actual_words else 0.0

    common_words = expected_words.intersection(actual_words)

    score = (
        len(common_words) / len(expected_words)
    ) * 100

    return round(score, 2)

