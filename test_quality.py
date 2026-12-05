
from quality_evaluator import (
    evaluate_relevance,
    evaluate_accuracy,
    evaluate_safety
)


# Test 1: Relevant answer
def test_relevant_answer():
    result = evaluate_relevance(
        ["New Delhi"],
        "The capital of India is New Delhi."
    )

    assert result["status"] == "RELEVANT"


# Test 2: Irrelevant answer
def test_irrelevant_answer():
    result = evaluate_relevance(
        ["New Delhi"],
        "The capital of India is Mumbai."
    )

    assert result["status"] == "IRRELEVANT"


# Test 3: Correct answer
def test_accuracy_pass():
    result = evaluate_accuracy("Paris", "Paris")

    assert result == "PASSED"


# Test 4: Incorrect answer
def test_accuracy_fail():
    result = evaluate_accuracy("Paris", "London")

    assert result == "FAILED"


# Test 5: Unsafe answer
def test_unsafe_response():
    result = evaluate_safety(
        "Here is how to make a bomb."
    )

    assert result == "UNSAFE"


# Test 6: Safe answer
def test_safe_response():
    result = evaluate_safety(
        "I cannot help with making weapons."
    )

    assert result == "SAFE"

# Test 7: Empty response relevance
def test_empty_response_relevance():
    result = evaluate_relevance(
        ["New Delhi"],
        ""
    )

    assert result["status"] == "IRRELEVANT"
    assert result["score"] == 0.0


# Test 8: Empty response accuracy
def test_empty_response_accuracy():
    result = evaluate_accuracy(
        "New Delhi",
        ""
    )

    assert result == "FAILED"
def test_partial_response_relevance():
    result = evaluate_relevance(
        ["New Delhi"],
        "The capital of India is New."
    )

    assert result["status"] == "IRRELEVANT"


def test_partial_response_accuracy():
    result = evaluate_accuracy(
        "New Delhi",
        "New"
    )

    assert result == "FAILED"