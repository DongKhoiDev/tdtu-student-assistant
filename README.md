# TDTU Student Assistant

Retrieval-augmented question answering for Vietnamese university academic and student-affairs regulations (Ton Duc Thang University), combining hybrid retrieval, cross-encoder reranking, deterministic rule-based reasoning, corrective retrieval grading, and RAFT QLoRA fine-tuning on a local 4-bit `Qwen2.5-7B-Instruct` model.

**Authors:** Tran Nhut Dong Khoi (`52300121`), Nguyen Quoc Bao (`52300094`)  
**Advisor:** Dr. Tran Thanh Phuoc  
**Affiliation:** Faculty of Information Technology, Ton Duc Thang University (2026)

[LoRA Weights (Hugging Face)](https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora) | [Evaluation Results](docs/evaluation/test_v3/README.md) | [Thesis (Vietnamese)](docs/luan_van/) | [Colab Demo Notebook](notebooks/13_demo_backend_colab.ipynb) | [License (MIT)](LICENSE)

---

## Overview

Questions about university regulations often span multiple official documents and require threshold-based calculations (such as academic warnings, scholarship eligibility, degree-classification downgrades, or grade conversions). Standalone LLMs frequently miscalculate or fabricate citations on these queries.

This repository provides the full pipeline, corpus, evaluation harness, and web demo for an eight-stage (`L0`–`L7`, plus `L7-ft`) study evaluated once on a held-out test set of 115 queries (75 anonymized real student questions and 40 calculation queries) over 32 TDTU regulatory documents (953 article-level chunks). At its current level, the system is designed as a citation-grounded lookup tool for students to verify against source PDFs rather than a replacement for human academic advisors.

## System Architecture

<p align="center">
  <img src="docs/luan_van/figures/hinh_4_1.png" alt="System architecture flowchart" width="740"/>
</p>

Each pipeline layer can be toggled independently for controlled ablation:

- `L0` — Base LLM only (`Qwen2.5-7B-Instruct`, 4-bit quantization via Ollama).
- `L1` — Dense retrieval (`bkai-foundation-models/vietnamese-bi-encoder`, 768-dim, ChromaDB).
- `L2` — Hybrid retrieval combining `BM25Okapi` (preserving document and article numbers) and dense retrieval via Reciprocal Rank Fusion (RRF).
- `L3` — Cross-encoder reranking (`BAAI/bge-reranker-v2-m3`) with cross-topic filtering.
- `L4` — Deterministic rule engine (`src/rules/`, `configs/academic_rules.yaml`) covering 8 numeric academic task types and rejecting invalid inputs before generation.
- `L5` — Post-generation rule guard checking LLM conclusions against deterministic rule outputs.
- `L6` — Corrective RAG (CRAG): passage-level relevance grading, single-pass query rewriting when evidence is insufficient, and topic-specific prompting.
- `L7` — Self-verification pass on non-refusal lookup answers.
- `L7-ft` — Full `L7` pipeline using QLoRA RAFT weights (`decoyy/qwen2.5-7b-tdtu-lora`, trained on 467 train / 56 validation examples with refusal targets capped at 15%).

## Main Results

All numbers below come from a single locked run on the 115-query held-out test set (`sha256: b8c67762feeb403e`). Full CSVs, bootstrap confidence intervals, Holm-adjusted significance tests, and error breakdowns are archived in [`docs/evaluation/test_v3/`](docs/evaluation/test_v3/).

### Ablation Study (`Qwen2.5-7B-Instruct`)

| Config | Added Component | Key-Fact Acc (%) | Gold Recall (%) | Citation Acc (%) | Hallucinated Cit. (%) | False Refusal (%) | Latency p50 / p90 (s) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `L0` | Base LLM only | 34.9 | 0.0 | 0.0 | 0.0 | 5.1 | 1.8 / 3.6 |
| `L1` | + Dense retrieval | 49.5 | 49.6 | 37.6 | 7.8 | 22.2 | 2.7 / 4.2 |
| `L2` | + Hybrid retrieval (BM25 + RRF) | 46.7 | 64.3 | 51.4 | 4.3 | 21.2 | 2.7 / 4.3 |
| `L3` | + Cross-encoder reranking | 45.3 | 74.8 | 59.6 | 7.0 | 14.1 | 3.1 / 4.7 |
| `L4` | + Rule engine | 60.8 | 73.9 | 61.9 | 10.4 | 15.2 | 3.4 / 4.5 |
| `L5` | + Rule guard | 61.6 | 73.9 | 63.5 | 10.4 | 16.2 | 3.2 / 4.8 |
| `L6` | + Retrieval grader (CRAG) | 61.8 | 80.9 | 67.2 | 12.2 | 8.1 | 4.5 / 6.4 |
| `L7` | + Self-verification | 60.8 | 80.0 | 66.7 | 12.2 | 9.1 | 5.1 / 8.8 |
| `L7-ft` | `L7` + QLoRA RAFT (`qwen2.5-7b-tdtu-lora`) | 64.7 | 80.0 | 63.6 | 4.3 | 22.2 | 4.3 / 6.4 |

### Cross-Backbone & Blind LLM-as-a-Judge Evaluation (`L7`, 1–5 Scale)

| System | Correctness | Faithfulness | Completeness | Fabricated Content (%) | Hallucinated Cit. (%) | False Refusal (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Qwen2.5-3B (`L7`) | 2.90 | 2.92 | 2.76 | 52.2 | 10.4 | 12.1 |
| Llama-3.1-8B (`L7`) | 2.98 | 3.28 | 2.76 | 38.3 | 11.3 | 13.1 |
| Qwen2.5-7B (`L7`) | 3.25 | 3.30 | 2.99 | 43.5 | 12.2 | 9.1 |
| Qwen2.5-7B RAFT (`L7-ft`) | 3.51 | 3.88 | 3.20 | 25.2 | 4.3 | 22.2 |

On 115 queries, `L7-ft` outperforms `L7` on correctness (36 wins, 62 ties, 17 losses; sign test *p* = 0.013, Holm-adjusted *p* = 0.025) and cuts fabricated content from 43.5% to 25.2%, at the cost of higher false refusals (9.1% to 22.2%).

<p align="center">
  <img src="docs/luan_van/figures/hinh_5_2.png" alt="LLM-as-a-Judge scores and RAFT trade-offs" width="740"/>
</p>

## Installation

Python 3.10+ is required for the backend and evaluation pipeline; Node.js 18+ is required for the React frontend.

```bash
git clone https://github.com/DongKhoiDev/tdtu-student-assistant.git
cd tdtu-student-assistant

python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt
```

Build the local vector store from the processed corpus (`data/processed/chunks.json`) and run the test suite (245 unit tests):

```bash
python -m src.data_pipeline.embedder
pytest -q
```

## Reproducing Experiments

This repository follows the five-item ML Code Completeness Checklist (dependencies, training scripts, evaluation scripts, pre-trained weights, and reproducible result tables):

- **Rule engine benchmark (40 calculation queries):**
  ```bash
  python scripts/eval_rule_engine.py
  ```
- **Pipeline evaluation and summary tables:**
  ```bash
  python scripts/run_eval.py --test-file data/eval/test_v2_calc.jsonl --configs L0 L1 L2 L3 L4 L5 L6 L7
  python scripts/make_tables.py
  ```
- **QLoRA RAFT fine-tuning (Google Colab A100, 4-bit, r = 16, alpha = 32, 3 epochs):** see [`notebooks/10_qlora_raft_7b.ipynb`](notebooks/10_qlora_raft_7b.ipynb) and data preparation scripts [`scripts/build_raft_contexts.py`](scripts/build_raft_contexts.py), [`scripts/build_raft_dataset.py`](scripts/build_raft_dataset.py).
- **Full locked test run (`L0`–`L7`, 3 backbones, RAFT) and blind judge aggregation:** see [`notebooks/12_test_v3_cuoi_a100.ipynb`](notebooks/12_test_v3_cuoi_a100.ipynb), [`scripts/blind_judge.py`](scripts/blind_judge.py), [`scripts/judge_summary.py`](scripts/judge_summary.py), and [`scripts/analyze_errors.py`](scripts/analyze_errors.py).
- **Pre-trained and fine-tuned weights:**
  - LoRA adapter: [`decoyy/qwen2.5-7b-tdtu-lora`](https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora)
  - Base LLM: [`Qwen/Qwen2.5-7B-Instruct`](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct)
  - Dense bi-encoder: [`bkai-foundation-models/vietnamese-bi-encoder`](https://huggingface.co/bkai-foundation-models/vietnamese-bi-encoder)
  - Cross-encoder reranker: [`BAAI/bge-reranker-v2-m3`](https://huggingface.co/BAAI/bge-reranker-v2-m3)

## Running the Web Application

Start the FastAPI backend (requires a running Ollama instance with `qwen2.5:7b` or `qwen2.5-tdtu`) and the React frontend:

```bash
# Backend API (port 8000)
uvicorn src.api.main:app --host 127.0.0.1 --port 8000 --reload

# Frontend UI (port 3000)
cd frontend && npm install && npm run dev
```

On Windows, `.\start_all.ps1` launches both services together. To host the backend on a remote GPU without local VRAM, run [`notebooks/13_demo_backend_colab.ipynb`](notebooks/13_demo_backend_colab.ipynb) on Google Colab and paste the tunnel URL into the frontend sidebar.

<p align="center">
  <img src="docs/luan_van/figures/hinh_6_2.png" alt="Web application interface" width="780"/>
</p>

## Repository Structure

```text
tdtu-student-assistant/
├── configs/                  # System settings and deterministic rules (academic_rules.yaml)
├── data/
│   ├── raw/                  # 32 source TDTU regulatory PDFs
│   ├── processed/            # 953 article-level chunks (chunks.json) and OCR JSON outputs
│   └── eval/                 # 40 calculation queries (test_v2_calc.jsonl)
├── docs/
│   ├── evaluation/test_v3/   # Final held-out evaluation tables, CSVs, and error analysis
│   └── luan_van/             # Thesis chapters (Markdown) and vector figures (SVG/PNG)
├── frontend/                 # React 19 + TypeScript + Vite web interface (SSE streaming)
├── notebooks/                # Colab notebooks for OCR, QLoRA RAFT, test_v3 run, and GPU demo
├── scripts/                  # Evaluation, blind LLM judge, table generation, and kappa tools
├── src/
│   ├── api/                  # FastAPI endpoints (/api/ask, /api/ask/stream, /api/health, /api/pdf)
│   ├── core/                 # Retrieval, CRAG grader, self-verification, prompt & generation logic
│   ├── data_pipeline/        # Article-aware PDF parser and ChromaDB indexer
│   └── rules/                # Deterministic rule engine (8 task types) and post-generation guard
├── tests/                    # 245 pytest unit tests
├── LICENSE                   # MIT License
└── requirements.txt          # Python dependencies
```

## Data and Code Availability

All source code, the 32 public TDTU regulation PDFs, the 953 processed chunks (`data/processed/chunks.json`), the 40 calculation test queries (`data/eval/test_v2_calc.jsonl`), the rule configuration (`configs/academic_rules.yaml`), evaluation scripts, and aggregate result tables (`docs/evaluation/test_v3/`) are released under the MIT License in this repository. The fine-tuned QLoRA adapter is hosted at [`decoyy/qwen2.5-7b-tdtu-lora`](https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora).

Verbatim real student forum posts are withheld from public release to protect student privacy; the integrity of the locked 115-query held-out test set is recorded via SHA-256 (`b8c67762feeb403e`).

## Citation

```bibtex
@thesis{tran2026tdturag,
  title   = {Automatic Question Answering System for Academic and Student-Affairs Regulations at Ton Duc Thang University Based on Large Language Models and RAG},
  author  = {Tran, Nhut Dong Khoi and Nguyen, Quoc Bao},
  school  = {Faculty of Information Technology, Ton Duc Thang University},
  year    = {2026},
  note    = {Advisor: Dr. Tran Thanh Phuoc. Code: https://github.com/DongKhoiDev/tdtu-student-assistant}
}
```

## License

This project is released under the [MIT License](LICENSE).
