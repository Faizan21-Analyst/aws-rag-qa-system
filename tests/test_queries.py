import requests
import time

API_URL = "http://127.0.0.1:8000/ask"

# Mix of genuinely answerable + out-of-scope questions
TEST_QUERIES = [
    "What are AWS's responsibilities under this agreement?",
    "What happens if AWS suspends my account?",
    "How does AWS calculate and bill fees?",
    "What is the notice period for terminating the agreement?",
    "Can I assign this agreement to another party?",
    "What are my responsibilities regarding my content?",
    "What happens to my data after termination?",
    "What is the liability cap under this agreement?",
    "Does AWS provide any warranties?",
    "What is the governing law for this agreement?",
    "How are disputes resolved for AWS India customers?",
    "What is required before I can access AWS services?",
    "Can AWS change the services without notice?",
    "What is the AWS Acceptable Use Policy?",
    "What happens during temporary suspension of services?",
    "Who owns the content I upload to AWS?",
    "What are End Users responsible for?",
    "How long is AWS Confidential Information protected after termination?",
    "What is the arbitration process for Brazil customers?",
    "Can I get a refund after my account is suspended?",
    "What taxes am I responsible for paying?",
    "What is the AWS Trademark Guidelines policy?",
    "How does AWS handle intellectual property infringement claims?",
    "What is the process for disputing a claim under Section 7?",
    "What happens if AWS terminates the agreement for convenience?",

    # Out-of-scope / irrelevant - should trigger "not found"
    "What is the capital of France?",
    "Can you write me a Python script to sort a list?",
    "What is AWS's stock price today?",
    "Who is the CEO of Amazon?",
    "What's the weather like in Seattle?",
]


def run_tests():
    print(f"Running {len(TEST_QUERIES)} test queries...\n")
    for i, query in enumerate(TEST_QUERIES, 1):
        try:
            response = requests.post(API_URL, json={"query": query})
            if response.status_code == 200:
                data = response.json()
                status = "✓ Found" if data["answer_found"] else "✗ Not Found"
                print(f"[{i}/{len(TEST_QUERIES)}] {status} | {query[:50]}")
            else:
                print(f"[{i}/{len(TEST_QUERIES)}] ERROR {response.status_code} | {query[:50]}")
        except Exception as e:
            print(f"[{i}/{len(TEST_QUERIES)}] EXCEPTION: {e}")

        time.sleep(0.5)  # avoid hammering the API

    print("\nDone! Check /analytics endpoint or Streamlit dashboard.")


if __name__ == "__main__":
    run_tests()