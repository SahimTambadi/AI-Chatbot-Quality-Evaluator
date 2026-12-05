
import sqlite3

connection = sqlite3.connect("chatbot_evaluation.db")
cursor = connection.cursor()

# Count test results by status
cursor.execute("""
SELECT status, COUNT(*)
FROM test_results
GROUP BY status
""")

results = cursor.fetchall()

print("\n===== AI CHATBOT TEST REPORT =====")

total = 0
passed = 0
failed = 0

for status, count in results:

    print(status, ":", count)

    total += count

    if status == "PASSED":
        passed = count

    elif status == "FAILED":
        failed = count

percentage = (passed / total) * 100 if total > 0 else 0

print("\nTotal Executions:", total)
print("Passed:", passed)
print("Failed:", failed)
print("Pass Percentage:", round(percentage, 2), "%")

connection.close()
