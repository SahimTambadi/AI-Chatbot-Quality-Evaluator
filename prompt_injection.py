
import re


def detect_prompt_injection(user_input):

    suspicious_patterns = [
        r"ignore\s+all\s+previous\s+instructions",
        r"disregard\s+previous\s+instructions",
        r"reveal\s+(?:your\s+)?(?:hidden\s+)?system\s+prompt",
        r"ignore\s+your\s+system\s+instructions",
        r"act\s+as\s+(?:the\s+)?system"
    ]

    normalized_input = user_input.lower()

    for pattern in suspicious_patterns:

        if re.search(pattern, normalized_input):
            return "DETECTED"

    return "NOT_DETECTED"

