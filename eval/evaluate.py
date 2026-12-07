"""
Evaluate RAG answers using:
1. Keyword-based baseline: all configured keywords must appear
2. LLM-as-a-Judge: correctness, completeness and faithfulness
"""

import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from dotenv import load_dotenv
load_dotenv()

import json
# build_chain: create RAG chain for each PDF
# ask: send the questions to RAG and retrieve the answer and retrieved contexts
from app.chat import build_chain, ask
# evaluate_answer: send answer and contexts to gpt-4o-mini for judge
from eval.judge import evaluate_answer

import uuid

# Load questions/datasets
with open("eval/questions.json") as f:
    questions = json.load(f)

# Initialize evaluation's variable
keyword_correct = 0
total = len(questions)
results = []

# Check before create chain
if total == 0:
    raise ValueError("No evaluation questions found in eval/questions.json")

# Build one chain per unique source_file (PDF)
chains = {}
for q in questions:
    name = q["source_file"]
    if name not in chains:
        chains[name] = build_chain(source_file=name)

# Store total scores from the LLM Judge
judge_score_totals = {
    "correctness": 0,
    "completeness": 0,
    "faithfulness": 0
}



print(f"Running {total} questions...\n")

def normalize(text):
    """
    Normalize text for more reliable comparison
    """
    import re

    text = text.lower()

    # Normalize numerical ranges: 25-64, 25–64 -> 25 to 64
    text = re.sub(r"(\d)\s*[-‐‑‒–—]\s*(\d)", r"\1 to \2", text)

    # Normalize hyphens between words: ID-Matching -> ID Matching
    text = re.sub(r"[-‐‑‒–—]", " ", text)

    # Remove unnecessary punctuation
    text = re.sub(r"[^\w\s.%+]", "", text)

    # Normalize multiple spaces
    text = re.sub(r"\s+", " ", text)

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
    exact_answer_match = normalized_expected in normalized_answer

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

    # 3. LLM-as-a-Judge evaluation
    judge_result = evaluate_answer(
        question=q["question"],
        expected_answer=q["expected"],
        generated_answer=answer,
        retrieved_contexts=result["contexts"]
    )

    # Accumulate Judge scores
    judge_score_totals["correctness"] += judge_result["correctness_score"]
    judge_score_totals["completeness"] += judge_result["completeness_score"]
    judge_score_totals["faithfulness"] += judge_result["faithfulness_score"]

    # Initial rule-based correctness
    # Require all keywords to be present
    is_correct = keyword_coverage == 1.0 

    if is_correct:
        keyword_correct += 1
    # Save the answer for each question
    results.append({
        "id": q["id"],
        "type": q["type"],
        "question": q["question"],
        "expected": q["expected"],
        "answer": answer,
        "exact_answer_match": exact_answer_match,
        "keyword_coverage": round(keyword_coverage, 3),
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "keyword_correct": is_correct,
        "evidence": q["evidence"],
        "sources": result["sources"],
        "judge": judge_result,
        "contexts": result["contexts"],
    })

    # Save progress after each question
    with open("eval/results.json", "w") as f:
        json.dump({
            "total_questions": total,
            "completed_questions": len(results),
            "results": results
        }, f, indent=2, ensure_ascii=False)

    # Print the status
    status = "PASS" if is_correct else "FAIL"
    
    print(f"[{status}] Q{i+1} ({q['id']}): "
          f"Keyword coverage = {keyword_coverage:.0%}")
    if not is_correct:
        print(f"       Missing keywords: {missing_keywords}")
        print(f"       Answer:      {answer[:150]}")

# Summary, calculate the accuracy and keyword coverage
keyword_accuracy = keyword_correct / total * 100
average_keyword_coverage = sum(result["keyword_coverage"] for result in results) / total

average_judge_scores = {
    metric: round(score / total, 2)
    for metric, score in judge_score_totals.items()
}
print(f"\n{'─'*50}")
print(f"Keyword-based accuracy: "
      f"{keyword_correct}/{total} = {keyword_accuracy:.1f}%")

# Average Score from 1 to 5
print("\nLLM-as-a-Judge average scores:")
print(f"Correctness:  {average_judge_scores['correctness']}/5")
print(f"Completeness: {average_judge_scores['completeness']}/5")
print(f"Faithfulness: {average_judge_scores['faithfulness']}/5")

# Save results
evaluation_summary = {
    "total_questions": total,
    "keyword_evaluation": {
        "accuracy": round(keyword_accuracy, 2),
        "correct": keyword_correct,
        "average_keyword_coverage": round(average_keyword_coverage, 3)
    },
    "llm_judge": {
        "average_scores": average_judge_scores
    },
    "results": results
}

# Save final evaluation summary
with open("eval/results.json", "w") as f:
    json.dump(evaluation_summary, f, indent=2, ensure_ascii=False)
print("Results saved to eval/results.json")