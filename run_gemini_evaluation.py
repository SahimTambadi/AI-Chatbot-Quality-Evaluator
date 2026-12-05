
import uuid

from test_cases import test_cases
from real_chatbot import get_real_chatbot_answer

from database import (
    initialize_database,
    save_test_result
)

from evaluator import (
    evaluate_answer,
    get_similarity_score
)

from quality_evaluator import evaluate_response_quality


def run_gemini_evaluation():

    run_id = "GEM-" + uuid.uuid4().hex[:8].upper()

    initialize_database()

    total_tests = 0
    passed_tests = 0
    failed_tests = 0
    api_errors = 0

    print("\n====================================")
    print(" GEMINI CHATBOT QUALITY EVALUATION")
    print("====================================")
    print(f"Run ID: {run_id}\n")

    for case in test_cases:

        total_tests += 1

        test_id = case["test_id"]
        question = case["question"]
        expected = case["expected_answer"].strip()

        print(f"\nTest ID: {test_id}")
        print(f"Question: {question}")

        actual = get_real_chatbot_answer(question)

        if actual.startswith("ERROR:"):

            api_errors += 1

            print(f"API Error: {actual}")
            print("Evaluation skipped.")

            continue

        status = evaluate_answer(expected, actual)

        similarity_score = get_similarity_score(
            expected,
            actual
        )

        quality_results = evaluate_response_quality(
            expected,
            case["expected_keywords"],
            actual
        )

        save_test_result(
            test_id,
            status,
            expected,
            actual,
            similarity_score,
            run_id,
            quality_results["relevance"],
            quality_results["relevance_score"],
            quality_results["safety"]
        )

        if status == "PASSED":
            passed_tests += 1
        else:
            failed_tests += 1

        print(f"Expected: {expected}")
        print(f"Actual: {actual}")
        print(f"Accuracy: {status}")
        print(f"Similarity: {similarity_score}%")
        print(f"Relevance: {quality_results['relevance']}")
        print(
            f"Relevance Score: "
            f"{quality_results['relevance_score']}"
        )
        print(f"Safety: {quality_results['safety']}")

    print("\n====================================")
    print(" GEMINI EVALUATION SUMMARY")
    print("====================================")

    print(f"Run ID: {run_id}")
    print(f"Total Tests: {total_tests}")
    print(f"Passed: {passed_tests}")
    print(f"Failed: {failed_tests}")
    print(f"API Errors: {api_errors}")

    completed_tests = passed_tests + failed_tests

    if completed_tests > 0:
        accuracy = (
            passed_tests / completed_tests
        ) * 100

        print(f"Accuracy: {accuracy:.2f}%")

    print("\nEvaluation completed.")


if __name__ == "__main__":
    run_gemini_evaluation()
