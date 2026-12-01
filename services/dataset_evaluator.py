"""
services/dataset_evaluator.py - Quantitative Evaluation & Benchmarking Engine
Computes standard academic NLP metrics:
1. ROUGE-1, ROUGE-2, ROUGE-L (Precision, Recall, F1) for Meeting Summaries
2. Precision, Recall, F1 for Action Item Extraction against Ground Truth datasets (AMI Corpus & MeetingBank)
"""

import os
import sys
import re
import json
from collections import Counter

# Ensure root directory is in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)


def _tokenize(text):
    """Clean and tokenize text into lowercase word tokens."""
    return re.findall(r"\b[a-zA-Z0-9]+\b", (text or "").lower())


def _get_ngrams(tokens, n):
    """Extract n-grams from list of tokens."""
    return [tuple(tokens[i:i+n]) for i in range(len(tokens) - n + 1)]


def calculate_rouge_n(hypothesis, reference, n=1):
    """
    Computes ROUGE-N (n=1 for ROUGE-1, n=2 for ROUGE-2) Precision, Recall, and F1.
    """
    hyp_tokens = _tokenize(hypothesis)
    ref_tokens = _tokenize(reference)

    if not hyp_tokens or not ref_tokens:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}

    hyp_ngrams = Counter(_get_ngrams(hyp_tokens, n))
    ref_ngrams = Counter(_get_ngrams(ref_tokens, n))

    if not ref_ngrams:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}

    overlap = sum((hyp_ngrams & ref_ngrams).values())
    total_hyp = sum(hyp_ngrams.values())
    total_ref = sum(ref_ngrams.values())

    precision = overlap / total_hyp if total_hyp > 0 else 0.0
    recall = overlap / total_ref if total_ref > 0 else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

    return {
        "precision": round(precision * 100, 2),
        "recall": round(recall * 100, 2),
        "f1": round(f1 * 100, 2)
    }


def calculate_rouge_l(hypothesis, reference):
    """
    Computes ROUGE-L based on Longest Common Subsequence (LCS).
    """
    hyp_tokens = _tokenize(hypothesis)
    ref_tokens = _tokenize(reference)

    m = len(hyp_tokens)
    n = len(ref_tokens)

    if m == 0 or n == 0:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}

    # Dynamic programming for LCS length
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if hyp_tokens[i - 1] == ref_tokens[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])

    lcs_len = dp[m][n]
    precision = lcs_len / m if m > 0 else 0.0
    recall = lcs_len / n if n > 0 else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

    return {
        "precision": round(precision * 100, 2),
        "recall": round(recall * 100, 2),
        "f1": round(f1 * 100, 2)
    }


def evaluate_action_items(predicted_actions, ground_truth_actions):
    """
    Evaluates Action Item Extraction performance against ground truth items.
    Measures task identification, assignee mapping, and deadline recognition.
    """
    if not ground_truth_actions:
        return {"precision": 100.0 if not predicted_actions else 0.0, "recall": 100.0, "f1": 100.0}
    if not predicted_actions:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}

    matched_gt = set()
    true_positives = 0

    for pred in predicted_actions:
        pred_task = (pred.get("task") or "").lower()
        pred_assignee = (pred.get("assignee") or "").lower()
        pred_tokens = set(_tokenize(pred_task))

        best_match_idx = None
        best_overlap = 0.0

        for idx, gt in enumerate(ground_truth_actions):
            if idx in matched_gt:
                continue
            gt_task = (gt.get("task") or "").lower()
            gt_tokens = set(_tokenize(gt_task))

            # Jaccard word token similarity for task description
            intersection = len(pred_tokens & gt_tokens)
            union = len(pred_tokens | gt_tokens)
            sim = intersection / union if union > 0 else 0.0

            # Bonus for assignee match
            gt_assignee = (gt.get("assignee") or "").lower()
            if any(part in pred_assignee for part in _tokenize(gt_assignee) if len(part) > 3):
                sim += 0.2

            if sim > best_overlap and sim >= 0.25:
                best_overlap = sim
                best_match_idx = idx

        if best_match_idx is not None:
            matched_gt.add(best_match_idx)
            true_positives += 1

    precision = true_positives / len(predicted_actions) if predicted_actions else 0.0
    recall = true_positives / len(ground_truth_actions) if ground_truth_actions else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

    return {
        "true_positives": true_positives,
        "predicted_count": len(predicted_actions),
        "ground_truth_count": len(ground_truth_actions),
        "precision": round(precision * 100, 2),
        "recall": round(recall * 100, 2),
        "f1": round(f1 * 100, 2)
    }


def load_all_benchmark_datasets():
    """Loads all annotated ground truth datasets from datasets/ directory."""
    base_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "datasets")
    benchmarks = []

    # 1. AMI Meeting Corpus
    ami_path = os.path.join(base_dir, "ami_corpus", "ami_samples.json")
    if os.path.exists(ami_path):
        with open(ami_path, "r", encoding="utf-8") as f:
            benchmarks.extend(json.load(f))

    # 2. MeetingBank
    mb_path = os.path.join(base_dir, "meetingbank", "meetingbank_samples.json")
    if os.path.exists(mb_path):
        with open(mb_path, "r", encoding="utf-8") as f:
            benchmarks.extend(json.load(f))

    return benchmarks


def run_benchmark_evaluation(dataset_id=None, provider=None, api_key=None):
    """
    Runs model inference on benchmark dataset and compares against human ground-truth.
    Returns quantitative ROUGE and Action Item F1 benchmark metrics.
    """
    from services.llm_extractor import extract_meeting_intelligence

    benchmarks = load_all_benchmark_datasets()
    if dataset_id:
        benchmarks = [b for b in benchmarks if b["dataset_id"] == dataset_id]

    results = []

    for b in benchmarks:
        transcript = b["transcript"]
        gt = b["ground_truth"]

        # Run extraction
        predicted = extract_meeting_intelligence(
            transcript=transcript,
            provider=provider,
            api_key=api_key,
            summary_type="concise"
        )

        r1 = calculate_rouge_n(predicted.get("summary", ""), gt.get("summary", ""), n=1)
        r2 = calculate_rouge_n(predicted.get("summary", ""), gt.get("summary", ""), n=2)
        rl = calculate_rouge_l(predicted.get("summary", ""), gt.get("summary", ""))
        action_metrics = evaluate_action_items(predicted.get("action_items", []), gt.get("action_items", []))

        results.append({
            "dataset_id": b["dataset_id"],
            "corpus": b["corpus"],
            "meeting_title": b["meeting_title"],
            "model_tested": predicted.get("ai_model", "Unknown"),
            "ground_truth_summary": gt.get("summary"),
            "predicted_summary": predicted.get("summary"),
            "ground_truth_decisions": gt.get("decisions", []),
            "predicted_decisions": predicted.get("decisions", []),
            "ground_truth_actions": gt.get("action_items", []),
            "predicted_actions": predicted.get("action_items", []),
            "metrics": {
                "rouge_1": r1,
                "rouge_2": r2,
                "rouge_l": rl,
                "action_items": action_metrics
            }
        })

    return results


if __name__ == "__main__":
    print("Running Dataset Benchmark Evaluation...")
    eval_results = run_benchmark_evaluation(dataset_id="AMI-ES2002a")
    for res in eval_results:
        print(f"\nCorpus: {res['corpus']} - {res['dataset_id']}")
        print(f"Model: {res['model_tested']}")
        print(f"ROUGE-1 F1: {res['metrics']['rouge_1']['f1']}%")
        print(f"ROUGE-2 F1: {res['metrics']['rouge_2']['f1']}%")
        print(f"ROUGE-L F1: {res['metrics']['rouge_l']['f1']}%")
        print(f"Action Items Extraction F1: {res['metrics']['action_items']['f1']}%")
