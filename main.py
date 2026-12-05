from test_cases import test_cases

passed = 0
failed = 0

for test in test_cases:

    expected = test["expected_answer"].strip().lower()
    actual = test["actual_answer"].strip().lower()

    if expected == actual:
        status = "PASSED"
        passed += 1
    else:
        status = "FAILED"
        failed += 1

    print("\n----------------------------")
    print("Test ID:", test["test_id"])
    print("Question:", test["question"])
    print("Expected:", test["expected_answer"])
    print("Actual:", test["actual_answer"])
    print("Status:", status)

total = len(test_cases)
percentage = (passed / total) * 100 if total > 0 else 0

print("\n======= FINAL REPORT =======")
print("Total:", total)
print("Passed:", passed)
print("Failed:", failed)
print("Pass Percentage:", round(percentage, 2), "%")