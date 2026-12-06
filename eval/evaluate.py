"""
Evaluation: run 20 questions, measure accuracy.
A answer is correct if the expected keyword appears in the answer.
"""

import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from dotenv import load_dotenv
load_dotenv()

import json
from app.chat import build_chain, ask

import uuid

# Load questions/datasets
with open("eval/questions.json") as f:
    questions = json.load(f)

# Build one chain per unique source_file (PDF)
chains = {}
for q in questions:
    name = q["source_file"]
    if name not in chains:
        chains[name] = build_chain(source_file=name)

# Initialize evaluation's variable
correct = 0
total = len(questions)
results = []

if total == 0:
    raise ValueError("No evaluation questions found in eval/questions.json")

print(f"Running {total} questions...\n")

def normalize(text):
    """
    Normalize text for more reliable comparison
    """
    import re

    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s.%+-]", "", text)

    return text.strip()

# Run each question

for i, q in enumerate(questions):
    chain = chains[q["source_file"]]
    #session_id = f"eval_{i}"
    # create a random and unique ID for each session
    session_id = str(uuid.uuid4())

    # Give RAG the question
    result = ask(chain, q["question"], session_id=session_id)

    answer = result["answer"]
    normalized_answer = normalize(answer)
    normalized_expected = normalize(q["expected"])
    
    #expected = q["expected"].lower()

    # 1. Exact match
    exact_match = normalized_expected in normalized_answer

    # 2. Keyword coverage
    keywords = q["keywords"]

    matched_keywords = []
    missing_keywords = []

    for keyword in keywords:
        if normalize(keyword) in normalized_answer:
            matched_keywords.append(keyword)
        else:
            missing_keywords.append(keyword)

    keyword_coverage = (
        len(matched_keywords) / len(keywords)
        if keywords else 0
    )

    # Initial rule-based correctness
    # Require all keywords to be present
    is_correct = keyword_coverage == 1.0 

    if is_correct:
        correct += 1

    # Save the answer for each question
    results.append({
        "id": q["id"],
        "type": q["type"],
        "question": q["question"],
        "expected": q["expected"],
        "answer": answer,
        "exact_match": exact_match,
        "keyword_coverage": round(keyword_coverage, 3),
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "correct": is_correct,
        "evidence": q["evidence"],
        "sources": result["sources"]
    })

    # Print the status
    status = "PASS" if is_correct else "FAIL"
    
    print(f"[{status}] Q{i+1} ({q['id']}): "
          f"Keyword coverage = {keyword_coverage:.0%}")
    if not is_correct:
        print(f"       Missing keywords: {missing_keywords}")
        print(f"       Answer:      {answer[:150]}")

# Summary, calculate the accuracy
accuracy = correct / total * 100
print(f"\n{'─'*50}")
print(f"Keyword-based accuracy: {correct}/{total} = {accuracy:.1f}%")
#print(f"Accuracy: {correct}/{total} = {accuracy:.1f}%")

# Save results
with open("eval/results.json", "w") as f:
    json.dump({"accuracy": accuracy,
               "total_question": total,
               "correct": correct,
               "results": results
                }, f, indent=2, ensure_ascii=False)
print("Results saved to eval/results.json")