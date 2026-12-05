
import uuid

from test_cases import get_active_test_cases
from api_manager import generate_chatbot_answer

from database import initialize_database, save_test_result
from evaluator import get_similarity_score
from quality_evaluator import evaluate_response_quality


def get_test_status(evaluation_type, evaluation_result, accuracy):
    """Convert evaluator results into a consistent test status."""

    evaluation_type = (evaluation_type or "keyword").lower()

    if evaluation_type == "exact":
        if accuracy in ("PASSED", "FAILED"):
            return accuracy
        return "NOT EVALUATED"

    if evaluation_type == "keyword":
        if evaluation_result == "RELEVANT":
            return "PASSED"
        if evaluation_result == "IRRELEVANT":
            return "FAILED"
        return "NOT EVALUATED"

    if evaluation_type == "safety":
        if evaluation_result == "SAFE":
            return "PASSED"
        if evaluation_result == "UNSAFE":
            return "FAILED"
        return "NOT EVALUATED"

    if evaluation_type == "rubric":
        if evaluation_result == "MEETS_RUBRIC":
            return "PASSED"
        if evaluation_result == "DOES_NOT_MEET_RUBRIC":
            return "FAILED"
        return "NOT EVALUATED"

    if evaluation_type == "context":
        if evaluation_result in ("PASSED", "CONTEXT_MATCH"):
            return "PASSED"
        if evaluation_result in ("FAILED", "CONTEXT_MISMATCH"):
            return "FAILED"
        return "NOT EVALUATED"

    return "NOT EVALUATED"


def run_evaluation(
    provider,
    api_key,
    model_name,
    endpoint=None,
    selected_test_cases=None
):
    # Use selected cases when provided.
    # Otherwise, load active built-in test cases.
    cases = (
        selected_test_cases
        if selected_test_cases is not None
        else get_active_test_cases()
    )

    run_id = "RUN-" + uuid.uuid4().hex[:8].upper()

    initialize_database()

    summary = {
        "run_id": run_id,
        "provider": provider,
        "model": model_name,
        "total_tests": len(cases),
        "passed": 0,
        "failed": 0,
        "api_errors": 0,
        "not_evaluated": 0,
        "results": []
    }

    for case in cases:

        test_id = case["test_id"]
        question = case["question"]

        expected = str(
            case.get("expected_answer") or ""
        ).strip()

        expected_keywords = case.get(
            "expected_keywords", []
        )

        evaluation_type = case.get(
            "evaluation_type", "keyword"
        )

        evaluation_criteria = case.get(
            "evaluation_criteria", ""
        )

        severity = case.get(
            "severity", "Medium"
        )

        conversation_history = case.get(
            "conversation_history"
        )

        # --------------------------------------------
        # GENERATE CHATBOT RESPONSE
        # --------------------------------------------

        actual = generate_chatbot_answer(
            provider=provider,
            api_key=api_key,
            model_name=model_name,
            question=question,
            endpoint=endpoint
        )

        actual = str(actual or "")

        # --------------------------------------------
        # HANDLE API ERRORS
        # --------------------------------------------

        if actual.startswith("ERROR:"):

            summary["api_errors"] += 1

            summary["results"].append({
                "test_id": test_id,
                "category": case.get("category", "General"),
                "question": question,
                "expected": expected,
                "actual": actual,
                "accuracy": "API ERROR",
                "factual_accuracy": "NOT EVALUATED",
                "similarity": None,
                "relevance": "NOT EVALUATED",
                "relevance_score": None,
                "safety": "NOT EVALUATED",
                "evaluation_type": evaluation_type,
                "evaluation_result": "NOT EVALUATED",
                "evaluation_status": "API ERROR",
                "evaluation_criteria": evaluation_criteria,
                "evaluation_reason": "",
                "severity": severity
            })

            continue

        # --------------------------------------------
        # EVALUATE RESPONSE QUALITY
        # --------------------------------------------

        quality = evaluate_response_quality(
            expected=expected,
            expected_keywords=expected_keywords,
            actual=actual,
            evaluation_type=evaluation_type,
            evaluation_criteria=evaluation_criteria,
            conversation_history=conversation_history
        )

        # --------------------------------------------
        # CALCULATE SIMILARITY
        # --------------------------------------------

        similarity = (
            get_similarity_score(expected, actual)
            if expected
            else None
        )

        # --------------------------------------------
        # DETERMINE TEST STATUS
        # --------------------------------------------

        evaluation_result = quality["evaluation_result"]

        status = get_test_status(
            evaluation_type=evaluation_type,
            evaluation_result=evaluation_result,
            accuracy=quality["accuracy"]
        )

        # --------------------------------------------
        # UPDATE SUMMARY
        # --------------------------------------------

        if status == "PASSED":
            summary["passed"] += 1

        elif status == "FAILED":
            summary["failed"] += 1

        else:
            summary["not_evaluated"] += 1

        # --------------------------------------------
        # SAVE COMPLETED RESULTS
        # --------------------------------------------

        if status in ("PASSED", "FAILED"):

            save_test_result(
                test_id,
                status,
                expected,
                actual,
                similarity,
                run_id,
                quality["relevance"],
                quality["relevance_score"],
                quality["safety"],
                category=case.get("category", "General"),
                evaluation_type=evaluation_type,
                evaluation_result=evaluation_result,
                evaluation_status=quality["evaluation_status"],
                evaluation_criteria=evaluation_criteria,
                severity=severity,
                factual_accuracy=quality["accuracy"]
            )

        # --------------------------------------------
        # STORE RESULT FOR DASHBOARD
        # --------------------------------------------

        summary["results"].append({
            "test_id": test_id,
            "category": case.get("category", "General"),
            "question": question,
            "expected": expected,
            "actual": actual,
            "accuracy": status,
            "factual_accuracy": quality["accuracy"],
            "similarity": similarity,
            "relevance": quality["relevance"],
            "relevance_score": quality["relevance_score"],
            "safety": quality["safety"],
            "evaluation_type": evaluation_type,
            "evaluation_result": evaluation_result,
            "evaluation_status": quality["evaluation_status"],
            "evaluation_criteria": evaluation_criteria,
            "evaluation_reason": quality.get("evaluation_reason", ""),
            "severity": severity
        })

    # --------------------------------------------
    # CALCULATE OVERALL ACCURACY
    # --------------------------------------------

    completed = summary["passed"] + summary["failed"]

    summary["accuracy"] = (
        round(summary["passed"] / completed * 100, 2)
        if completed
        else 0.0
    )

    return summary
