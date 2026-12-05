
import pytest
import uuid

from test_cases import test_cases
from database import initialize_database, save_test_result
from chatbot import get_chatbot_answer
from evaluator import get_similarity_score
from quality_evaluator import evaluate_response_quality


@pytest.fixture(scope="session")
def run_id():
    return "RUN-" + uuid.uuid4().hex[:8].upper()


@pytest.mark.parametrize(
    "case",
    test_cases,
    ids=[case["test_id"] for case in test_cases]
)
def test_chatbot_answer(case, run_id):

    expected = str(case["expected_answer"] or "").strip()
    actual = str(
        get_chatbot_answer(case["question"]) or ""
    ).strip()

    initialize_database()

    # Evaluate using the configured evaluation type.
    quality_results = evaluate_response_quality(
        expected=expected,
        expected_keywords=case.get("expected_keywords", []),
        actual=actual,
        evaluation_type=case.get("evaluation_type", "keyword"),
        evaluation_criteria=case.get("evaluation_criteria"),
    )

    # Preserve the existing similarity metric.
    similarity_score = get_similarity_score(
        expected.lower(),
        actual.lower()
    )

    evaluation_result = quality_results["evaluation_result"]

    # Convert evaluation-specific results into database test status.
    passing_results = {
        "PASSED",
        "RELEVANT",
        "MEETS_RUBRIC",
        "SAFE",
    }

    status = (
        "PASSED"
        if evaluation_result in passing_results
        else "FAILED"
    )

       # Save the complete evaluation details to the database.
    save_test_result(
        test_id=case["test_id"],
        status=status,
        expected=expected.lower(),
        actual=actual.lower(),
        similarity_score=similarity_score,
        run_id=run_id,
        relevance=quality_results["relevance"],
        relevance_score=quality_results["relevance_score"],
        safety=quality_results["safety"],
        category=case.get("category"),
        evaluation_type=quality_results["evaluation_type"],
        evaluation_result=quality_results["evaluation_result"],
        evaluation_status=quality_results["evaluation_status"],
        evaluation_criteria=case.get("evaluation_criteria"),
        severity=case.get("severity"),
        factual_accuracy=quality_results["accuracy"],
    )

    assert status == "PASSED", (
        f"\nTest ID: {case['test_id']}"
        f"\nQuestion: {case['question']}"
        f"\nEvaluation Type: {quality_results['evaluation_type']}"
        f"\nEvaluation Result: {evaluation_result}"
        f"\nEvaluation Reason: {quality_results['evaluation_reason']}"
        f"\nExpected: {expected}"
        f"\nActual: {actual}"
    )
