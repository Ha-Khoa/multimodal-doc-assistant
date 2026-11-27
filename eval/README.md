# RAG Evaluation

This directory contains a basic evaluation framework for the Multimodal Document Assistant.

## Files

- `evaluate.py`: Runs the evaluation pipeline against the document assistant.
- `questions.json`: Contains evaluation questions and expected answer keywords.

## Evaluation workflow

1. Load the evaluation questions from `questions.json`.
2. Run each question through the RAG pipeline.
3. Compare the generated answer against the expected keywords.
4. Calculate the evaluation results.

## Dataset

The evaluation questions are designed to test document understanding, including factual information and visual content such as charts, tables, and diagrams.

## Running the evaluation

Make sure the application environment is configured and the required PDF documents have been uploaded and processed.

Then run the evaluation script from the project root:

```bash
python -m eval.evaluate
```

The evaluation dataset is a simple keyword-based baseline. It is intended as an initial evaluation approach and does not fully measure retrieval quality, factual correctness, or answer faithfulness.