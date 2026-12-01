# Dataset Specifications — AI Meeting Summary & Action Tracker (B06 — FAIR-AI-06)

This document provides complete documentation of the **training, pre-training, and benchmark evaluation datasets** used in this project, answering the core requirements outlined in the project syllabus sheet.

---

## 📑 Table of Contents
1. [Overview of Datasets in the System](#1-overview-of-datasets-in-the-system)
2. [Stage 1: Speech-to-Text Training Dataset (Whisper)](#2-stage-1-speech-to-text-training-dataset-whisper)
3. [Stage 2: Benchmark Meeting Corpora (AMI & MeetingBank)](#3-stage-2-benchmark-meeting-corpora-ami--meetingbank)
4. [Stage 3: LLM Instruction-Tuning Dataset (`training_finetune_dataset.jsonl`)](#4-stage-3-llm-instruction-tuning-dataset-training_finetune_datasetjsonl)
5. [Evaluation Metrics & Benchmark Protocol](#5-evaluation-metrics--benchmark-protocol)
6. [How to Run Dataset Benchmarking](#6-how-to-run-dataset-benchmarking)

---

## 1. Overview of Datasets in the System

Meeting intelligence requires two distinct machine learning stages:
1. **Acoustic Speech-to-Text (STT):** Pre-trained on 680,000 hours of audio data to reliably transcribe varied accents, conversational overlaps, and background room noise.
2. **Generative Intelligence (LLM):** Benchmarked and instruction-tuned on specialized meeting corpora with ground-truth summaries, decisions, and action item annotations.

```
+---------------------------------------------------------------------------------------+
|                                    PROJECT DATASETS                                   |
+-------------------------------------------+-------------------------------------------+
| A. Speech-to-Text Training Data           | B. Meeting Intelligence & Action Benchmarks|
| - OpenAI Whisper 680,000 Hours Dataset    | - AMI Meeting Corpus (ES2002a, ES2002b)   |
|   • 438,000 hrs English Speech            | - MeetingBank (Denver, Seattle Councils)  |
|   • 117,000 hrs Multilingual (96 langs)   | - LLM Fine-Tuning JSONL (ChatML schema)   |
|   • 125,000 hrs Speech Translation        |                                           |
+-------------------------------------------+-------------------------------------------+
```

---

## 2. Stage 1: Speech-to-Text Training Dataset (Whisper)

The Speech-to-Text engine uses **OpenAI Whisper (`whisper-large-v3`)**, which was trained on one of the largest audio-text corpora ever assembled:

* **Total Dataset Size:** **680,000 hours** of diverse acoustic audio.
* **Acoustic Representation:** Audio resampled to 16,000 Hz and converted into an 80-channel log-magnitude Mel spectrogram using a 25ms window and 10ms hop size.
* **Weakly Supervised Web Data:** Collected from public discussions, podcasts, meetings, lectures, and interviews to ensure high noise robustness.

### Dataset Distribution:
| Subset Category | Training Hours | Percentage | Description |
| :--- | :--- | :--- | :--- |
| **English ASR** | 438,000 hrs | **65%** | Supervised English transcription across colloquial and formal speech. |
| **Multilingual ASR** | 117,000 hrs | **17%** | Covers 96 world languages for multilingual meeting environments. |
| **Speech Translation** | 125,000 hrs | **18%** | Direct translation from foreign language audio into English text. |

*Reference Specification File:* [`datasets/whisper_dataset_info.json`](file:///c:/Users/HP/OneDrive/Desktop/final%20year%20project/datasets/whisper_dataset_info.json)

---

## 3. Stage 2: Benchmark Meeting Corpora (AMI & MeetingBank)

The project directly integrates the two benchmark corpora highlighted in your university project syllabus:

### A. AMI Meeting Corpus (Augmented Multi-party Interaction)
* **Citation:** Carletta, J. et al. (2005). *"The AMI Meeting Corpus: A Pre-announcement."*
* **Domain:** Corporate product development teams designing a smart television remote control across 4 distinct roles (Project Manager, Marketing Expert, User Interface Designer, Industrial Designer).
* **Dataset Contents:**
  - 100 hours of multi-modal, synchronized audio and video.
  - Verbatim human transcripts with speaker turns.
  - Human-annotated **Abstractive Summaries**.
  - Explicit **Decision Lists** (e.g., casing materials, rechargeable battery).
  - Dialogue acts categorized into **Action Items** (with assigned owners and delivery deadlines).
* **Included in Project:** [`datasets/ami_corpus/ami_samples.json`](file:///c:/Users/HP/OneDrive/Desktop/final%20year%20project/datasets/ami_corpus/ami_samples.json)

### B. MeetingBank Corpus
* **Citation:** Hu, Y. et al. (2023). *"MeetingBank: A Benchmark Dataset for Meeting Summarization."*
* **Domain:** Municipal city council committee sessions (e.g., Denver, Seattle, Boston).
* **Dataset Contents:**
  - 6,888 authentic public council meetings (1,366 hours).
  - Multi-speaker transcripts with formal legal procedures and open deliberations.
  - Human ground-truth committee summaries, formal resolutions, passed ordinances, and civic action items.
* **Included in Project:** [`datasets/meetingbank/meetingbank_samples.json`](file:///c:/Users/HP/OneDrive/Desktop/final%20year%20project/datasets/meetingbank/meetingbank_samples.json)

---

## 4. Stage 3: LLM Instruction-Tuning Dataset (`training_finetune_dataset.jsonl`)

To train or fine-tune an LLM (such as Llama-3, Mistral, or GPT-4o-mini) to produce structured JSON containing summaries, decisions, and action items, we format the dataset in standard **ChatML JSONL** format.

### Schema Definition:
```json
{
  "messages": [
    {
      "role": "system",
      "content": "You are an expert AI Meeting Analyst. Output strict JSON with keys: summary, key_topics, decisions, action_items (each having task, assignee, due_date, priority, status), participants."
    },
    {
      "role": "user",
      "content": "Meeting Transcript:\n<VERBATIM_DIALOGUE_TRANSCRIPT>"
    },
    {
      "role": "assistant",
      "content": "{\"summary\": \"...\", \"key_topics\": [...], \"decisions\": [...], \"action_items\": [{\"task\": \"...\", \"assignee\": \"...\", \"due_date\": \"...\", \"priority\": \"High|Medium|Low\", \"status\": \"Pending\"}], \"participants\": [...]}"
    }
  ]
}
```

*Dataset Location:* [`datasets/training_finetune_dataset.jsonl`](file:///c:/Users/HP/OneDrive/Desktop/final%20year%20project/datasets/training_finetune_dataset.jsonl)  
*Compatibility:* Directly compatible with **OpenAI Fine-Tuning API**, **Hugging Face TRL (SFTTrainer)**, **Unsloth LoRA/QLoRA**, and **Axolotl**.

---

## 5. Evaluation Metrics & Benchmark Protocol

To scientifically prove the model's accuracy, the project implements quantitative NLP evaluation metrics in [`services/dataset_evaluator.py`](file:///c:/Users/HP/OneDrive/Desktop/final%20year%20project/services/dataset_evaluator.py):

### 1. ROUGE Metrics for Meeting Summaries
* **ROUGE-1:** Overlap of unigrams (single words) between generated summary and human ground-truth summary.
* **ROUGE-2:** Overlap of bigrams (two consecutive words), measuring fluency and contextual phrasing.
* **ROUGE-L:** Longest Common Subsequence (LCS), assessing structural coherence without requiring consecutive word matches.

$$\text{ROUGE-N Precision} = \frac{\sum \text{overlap n-grams}}{\sum \text{generated n-grams}}$$
$$\text{ROUGE-N Recall} = \frac{\sum \text{overlap n-grams}}{\sum \text{reference n-grams}}$$
$$\text{ROUGE-N F1} = \frac{2 \times \text{Precision} \times \text{Recall}}{\text{Precision} + \text{Recall}}$$

### 2. Action Item Extraction Metrics
Compares AI-extracted action items against human ground-truth action items:
* **True Positive (TP):** Extracted action item matches ground-truth task description (Jaccard token overlap $\ge 0.25$) and correctly attributes the responsible person.
* **False Positive (FP):** Action item generated by AI that does not correspond to any ground-truth directive.
* **False Negative (FN):** Ground-truth action item missed by the AI.

$$\text{Precision} = \frac{\text{TP}}{\text{TP} + \text{FP}}, \quad \text{Recall} = \frac{\text{TP}}{\text{TP} + \text{FN}}, \quad \text{F1} = \frac{2 \times \text{Precision} \times \text{Recall}}{\text{Precision} + \text{Recall}}$$

---

## 6. How to Run Dataset Benchmarking

### Method 1: Using the Command Line
Run the benchmark evaluator directly in your terminal:
```bash
python services/dataset_evaluator.py
```

### Method 2: In the Web Dashboard
Navigate to the **"Datasets & Benchmark"** tab in the web interface to inspect ground-truth vs AI outputs side-by-side and trigger live evaluations with a single click.
