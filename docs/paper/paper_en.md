# Neuro-Symbolic Corrective RAG and RAFT Fine-Tuning for Vietnamese University Regulation Question Answering

**Tran Nhut Dong Khoi**¹, **Nguyen Quoc Bao**¹, and **Tran Thanh Phuoc**¹*

¹ Faculty of Information Technology, Ton Duc Thang University, Ho Chi Minh City, Vietnam  
* Corresponding author: `tranthanhphuoc@tdtu.edu.vn`

**Reproducibility Resources:** Source code, corpus chunks, and evaluation scripts at `https://github.com/DongKhoiDev/tdtu-student-assistant` | Fine-tuned LoRA weights at `https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora`

---

## Abstract

University students frequently ask complex questions about academic and student-affairs regulations—such as scholarship eligibility, academic warnings, degree classification downgrades, and grade conversions—whose answers span multiple official documents and require deterministic threshold calculations. Standalone large language models (LLMs) often hallucinate clauses or miscalculate numeric rules in this setting. In this paper, we present and rigorously evaluate a local, 4-bit quantized **Neuro-Symbolic Corrective Retrieval-Augmented Generation (RAG)** system for Vietnamese university regulations at Ton Duc Thang University (TDTU). Our corpus comprises 32 official documents (345 pages, including 16 documents processed with OCR) segmented into 953 article-level chunks. The pipeline combines BM25Okapi and dense Vietnamese bi-encoder retrieval via Reciprocal Rank Fusion (RRF), cross-encoder reranking, a deterministic Python rule engine covering eight numeric academic task types, a corrective retrieval grader (CRAG), and a self-verification step. We further fine-tune Qwen2.5-7B-Instruct using QLoRA under Retrieval-Augmented Fine-Tuning (RAFT) on 467 training and 56 validation examples built from anonymized real student questions with refusal targets capped at 15%.

We conduct a single-pass controlled ablation across eight configurations (`L0`–`L7`) and three backbone LLMs (`Qwen2.5-3B`, `Qwen2.5-7B`, and `Llama-3.1-8B`) on a locked, SHA-256-verified held-out test set of 115 queries (75 anonymized real student questions and 40 independently solved calculation queries). On `Qwen2.5-7B`, key-fact accuracy increases from 34.9% (`L0`) to 60.8% (`L7`), with the rule engine delivering the largest statistically significant gain (+15.5 percentage points, *p* = 0.002). Hybrid retrieval and reranking raise gold-passage recall from 49.6% to 74.8%. In blind LLM-as-a-Judge evaluation (460 judgments, validated by two independent human raters on a stratified 40-item subset yielding Spearman ρ = 0.79 / 0.67 / 0.72), the RAFT fine-tuned model (`L7-ft`) outperforms the base model on correctness (3.51 vs. 3.25 on a 5-point scale; sign test *p* = 0.013, Holm-adjusted *p* = 0.025) and reduces fabricated content from 43.5% to 25.2% (and hallucinated citations from 12.2% to 4.3%), at the cost of increasing false refusals from 9.1% to 22.2%. Notably, self-verification provides no measurable gain while raising p90 latency from 6.4 s to 8.8 s, and fine-tuning without retrieval (`L0-ft`) drops key-fact accuracy to 12.9%, confirming that RAFT teaches contextual grounding rather than memorization. We release our code, processed corpus, evaluation suite, and adapter weights to support reproducible research on low-resource Vietnamese administrative QA.

**Keywords:** Retrieval-Augmented Generation, Large Language Models, University Regulations, Rule-Based Reasoning, RAFT Fine-Tuning, Ablation Study, Vietnamese NLP.

---

## 1. Introduction

Higher education institutions publish extensive academic and student-affairs regulations covering tuition, scholarships, academic probation, examination procedures, foreign language proficiency standards, and graduation requirements. Students seeking answers to personal academic situations rarely read full PDFs; instead, they submit informal questions describing specific credit counts, GPAs, disciplinary records, or procedural deadlines. While modern large language models (LLMs) demonstrate strong Vietnamese fluency, deploying them directly on institutional regulations introduces three critical failure modes:

1. **Numeric and Conditional Reasoning Failures.** Even when an LLM retrieves the correct regulatory threshold, it frequently commits arithmetic errors, reverses inequality comparisons, or overlooks secondary conditions. In high-stakes decisions such as academic warnings or graduation classification downgrades, a single miscalculation produces an incorrect verdict.
2. **Vocabulary Mismatch in Administrative Retrieval.** Students express queries colloquially (e.g., *"bị đuổi học"*, *"rớt môn"*), whereas formal documents use legalistic terminology (*"buộc thôi học"*, *"học lại"*). Moreover, multiple regulations share nearly identical disciplinary criteria that apply to different administrative processes (commendations vs. scholarships vs. graduation), causing naive dense retrieval to surface topically similar but inapplicable clauses.
3. **Unfaithful Generation and Hallucinated Citations.** Even when the ground-truth passage is placed in the context window, general-purpose LLMs still extrapolate outside the text, invent article numbers, or contradict regulatory statements. In our experiments, an un-tuned 7B model introduced fabricated content on 33 of 54 lookup and procedural queries for which it successfully retrieved the gold passage.

A fourth, often overlooked challenge is **evaluation integrity**. Early-stage synthetic question-answer pairs created from regulation templates often suffer from lexical leakage and inflated metrics (e.g., BLEU/ROUGE) that fail to reflect real student queries.

To address these challenges without relying on proprietary commercial APIs for inference, we design and evaluate a **Neuro-Symbolic Corrective RAG** system running locally in 4-bit quantization (`Qwen2.5-7B-Instruct`). Our study makes four main contributions:

- **Real-Question Benchmark and Corpus.** We construct a 953-chunk Vietnamese regulation corpus from 32 official TDTU documents (16 containing scanned pages processed with OCR) and a locked held-out test set of 115 queries (75 anonymized real student forum questions and 40 independently verified calculation problems) protected against train–test leakage using two-stage deduplication and a SHA-256 hash.
- **Controlled Eight-Stage Ablation (`L0`–`L7`).** We systematically quantify the marginal contribution of dense retrieval, hybrid BM25+RRF retrieval, cross-encoder reranking, deterministic rule-based reasoning, rule-based post-checking, corrective retrieval grading (CRAG), and self-verification across three open-weight backbones (`Qwen2.5-3B`, `Qwen2.5-7B`, and `Llama-3.1-8B`), reporting bootstrap 95% confidence intervals and Holm-adjusted significance tests.
- **RAFT Fine-Tuning Trade-Off Analysis.** We construct RAFT training data from real anonymized queries paired with retrieved gold and distractor passages (limiting refusal targets to 15%) and demonstrate empirically that RAFT reduces hallucinations and improves blind judge scores only when paired with the full retrieval pipeline—while quantifying its adverse impact on false refusal rates.
- **Transparent Negative Results and Open Artifacts.** We report negative findings honestly—including the null effect of same-context self-verification, JSON formatting collapse on 3B models (110/115 failures), and the sensitivity of refusal thresholds—and publicly release code, unit tests, corpus chunks, and LoRA weights.

The remainder of this paper is organized as follows. Section 2 reviews related work. Section 3 describes the corpus, real-question dataset, and quality controls. Section 4 details the system architecture and RAFT fine-tuning setup. Section 5 presents the experimental protocol, main ablation results, cross-backbone comparisons, RAFT trade-offs, and error analysis. Section 6 discusses limitations, deployment considerations, and reproducibility. Section 7 concludes the paper.

---

## 2. Related Work

### 2.1 Retrieval-Augmented Generation and Hybrid Retrieval

Retrieval-Augmented Generation (RAG) grounds LLM outputs in external knowledge sources retrieved at inference time, reducing factual hallucinations on knowledge-intensive tasks [5], [6]. Dense passage retrieval encodes queries and passages into a shared embedding space using bi-encoders [7], such as `vietnamese-bi-encoder` for Vietnamese [8]. However, dense embeddings can miss exact identifiers such as document numbers or article citations. Combining sparse lexical scoring (BM25 [10]) with dense retrieval via Reciprocal Rank Fusion (RRF) [11] and subsequently reranking top candidates with a cross-encoder [12], [13] consistently improves recall on legal and administrative corpora.

### 2.2 Corrective RAG, Self-Verification, and Neuro-Symbolic Reasoning

Standard RAG blindly passes top-*k* retrieved passages to the generator. Corrective RAG (CRAG) [14] introduces a lightweight retrieval evaluator to classify evidence quality and trigger query rewriting when retrieved context is insufficient. Self-Refine and Self-RAG [15] incorporate self-critique passes to revise draft responses. While effective on large proprietary models, their reliability on 3B–8B quantized open-weight models remains underexplored.

For numeric and conditional queries, Program-Aided Language Models (PAL) offload arithmetic and logic to deterministic external interpreters rather than relying on next-token prediction. In institutional regulation QA, pairing LLMs with an explicit YAML-configured rule engine guarantees reproducibility, auditability, and zero arithmetic drift whenever regulatory thresholds apply.

### 2.3 Vietnamese Academic and Legal QA Systems

Recent Vietnamese university QA systems illustrate the trade-off between proprietary APIs and open-weight local models. Table 1 compares our system against representative published systems.

**Table 1.** Comparison of Vietnamese university and educational RAG systems.

| System | Domain | Retrieval / Architecture | Generator Model | Evaluation Set | Local Open-Weight |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **REBot** (2025) | Academic regulations (CTU) | PhoBERT + CatRAG + FastText | GPT-4o-mini / Mistral API | 1,313 expert-authored QA pairs | No |
| **URAG** (2025) | Admissions (HCMUT) | FAQ matching + dense vector | `ura-llama-7b` | 500 real student questions | Yes |
| **MARAUS** (2025) | Admissions (UTT) | Hybrid BM25 + dense + multi-agent | GPT-4o-mini API | 6,079 real logs; 100 hallucination pairs | No |
| **ChatCVHT** (2026) | Academic advising (PNTU) | RAG over institutional docs | API-based LLM | Internal advising evaluation | No |
| **Ours (TDTU)** | **Academic & student-affairs** | **Hybrid BM25+RRF + Rerank + Rule Engine + CRAG + Self-Verify** | **Qwen2.5-7B-Instruct (4-bit) + QLoRA RAFT** | **115 locked (75 real + 40 calc)** | **Yes** |

Unlike prior systems relying on commercial APIs or synthetic expert-written benchmarks, our work evaluates a fully local 4-bit open-weight stack on anonymized real student forum questions using locked held-out testing, statistical significance testing, and cross-model replication.

---

## 3. Corpus and Dataset Construction

### 3.1 Regulation Corpus and OCR Processing

We collected 32 official TDTU regulatory documents totaling 345 pages from the Student Portal at collection time, covering academic management, grading, credit transfers, academic warnings, graduation classification, scholarships, student conduct, English proficiency certificates, and tuition refund policies. Sixteen documents contained scanned pages (171 pages total), which were processed using OCR with confidence-based filtering. Sixty low-confidence scanned pages (including 54 pages from the tuition refund regulation) were excluded to prevent noisy OCR text from corrupting retrieval; this omission is documented as a data limitation in Section 6.

Structured regulations were segmented along *Chapter / Section / Article / Clause* boundaries using regular expressions. Articles longer than 1,200 characters were split further at clause and sentence boundaries with overlap to preserve context. Unstructured documents (guides, appendices, office directories) were segmented by fixed character budgets. The final corpus consists of **953 chunks** indexed in both ChromaDB (768-dim cosine similarity) and BM25Okapi. Each chunk stores metadata including document name, article/clause title, PDF page number, and source path for verifiable inline citations.

### 3.2 Real Student Questions, Anonymization, and Deduplication

To avoid the optimism bias of author-written questions, we collected **871 real Vietnamese student questions** from TDTU student community forums. All posts were anonymized automatically by replacing student IDs (8-digit MSSV), personal links, phone numbers, email addresses, and self-introduced names with placeholder tokens (`[mssv]`, `[link]`, `[sđt]`, `[email]`, `[tên]`), followed by manual inspection of flagged capitalized phrases.

Questions were partitioned into:
- **Held-out test set (`test_v3`, 115 queries):** 75 anonymized real student questions (`tra cứu`: 45, `thủ tục`: 20, `tính toán`: 2, `ngoài phạm vi`: 6, `mơ hồ`: 2) plus **40 independently authored calculation queries** covering all eight rule-engine task types.
- **Development set (`dev`, 60 queries):** Used exclusively for prompt refinement and choosing the RAFT refusal cap.
- **RAFT training pool (732 real queries):** Disjoint from `test_v3`, `dev`, and the `v2` probe set.

To eliminate leakage across splits, we enforced two-stage deduplication: (1) character 3-gram Jaccard similarity threshold (≥ 0.50), and (2) maximum cosine embedding similarity verification. The locked `test_v3` real subset was frozen prior to the final experimental run via SHA-256 checksum (`b8c67762feeb403e`).

![Figure 1: Distribution of evaluation questions and composition of RAFT fine-tuning dataset](../../docs/luan_van/figures/hinh_3_1.png)
*Figure 1. (a) Distribution of five query categories across the locked held-out test set (115 queries) and development set (60 queries). (b) Composition of the 523 RAFT fine-tuning examples (467 train / 56 validation), with refusal targets capped at 14.9%.*

### 3.3 Reference Answers and RAFT Training Data

Reference answers for the 75 real test queries were drafted by a commercial LLM (Claude Opus) reading the anonymized query and retrieved regulatory passages, then checked automatically for verbatim quote alignment and reviewed by an independent model pass. The research team manually audited all 26 revised answers plus 10 randomly sampled answers (fixed seed), achieving **34/36 pass (94.4%)**. Two edge cases—one mismatched certificate cohort (`t3_R463`) and one ambiguous repeated-retake clause (`t3_R439`)—were retained unchanged in the frozen test set and documented as limitations.

For RAFT fine-tuning, each of the 732 remaining real queries was paired with top retrieved passages from the system's own retriever (containing both gold and distractor chunks). Roughly 20% of answerable queries were converted into distractor-only negative samples with refusal targets. After removing 7 samples failing verbatim quote checks and capping total refusal targets at 15% (following our development-set ablation where 30% caused 45.9% false refusals), the final dataset comprised **523 examples**, split by query into **467 training** and **56 validation** examples (Figure 1b).

---

## 4. Methodology

### 4.1 System Architecture (`L0`–`L7`)

Figure 2 illustrates the modular seven-stage architecture, where each component can be toggled independently for ablation.

![Figure 2: End-to-end system architecture flowchart](../../docs/luan_van/figures/hinh_4_1.png)
*Figure 2. End-to-end architecture of the proposed Neuro-Symbolic Corrective RAG system. Labels `L1`–`L7` indicate which modules are enabled in each ablation configuration.*

1. **Deterministic Rule Engine (`L4`).** Thresholds, conversion tables, and downgrade rules are stored in a declarative YAML configuration (`configs/academic_rules.yaml`), each linked to its source article and clause. Using keyword triggers and regular expressions, the module classifies eight numeric academic problem types (graduation downgrade, academic warning/dismissal, scholarship criteria, conduct score grading, internship-to-conduct conversion, semester GPA, academic standing, and grade conversion) and extracts numeric parameters. If required inputs are missing or physically impossible (e.g., GPA > 10 or retaken credits > total credits), the engine returns a deterministic message directly without invoking the LLM.
2. **Hybrid Retrieval and Reranking (`L1`–`L3`).** Queries are expanded with a curated mapping from colloquial terms to formal regulatory phrases. Dense retrieval uses `bkai-foundation-models/vietnamese-bi-encoder` (768-dim) in ChromaDB; sparse retrieval runs BM25Okapi in parallel with document/article titles indexed inside each chunk. The two ranked lists are merged via RRF:
   $$\mathrm{RRF}(d) = \frac{w_{\mathrm{dense}}}{k + \mathrm{rank}_{\mathrm{dense}}(d)} + \frac{w_{\mathrm{sparse}}}{k + \mathrm{rank}_{\mathrm{sparse}}(d)}$$
   The top 20 RRF candidates are reranked by the multilingual cross-encoder `BAAI/bge-reranker-v2-m3`, followed by cross-topic filtering to remove inapplicable regulations.
3. **Corrective Retrieval Grader (`L6`).** Adapted from CRAG [14], the local 7B model grades 15 candidate passages (each truncated to ~700 characters) for relevance. Programmatic rules aggregate the labels into three verdicts: *sufficient*, *ambiguous*, or *insufficient*. The top 3 reranked passages are always preserved, and up to 5 total passages are selected. Only when evidence is judged *insufficient* does the model perform a single query rewrite and re-retrieval pass.
4. **Prompt Assembly and Generation.** Prompts combine general grounding rules, topic-specific guidance (`L6`), deterministic rule-engine calculation blocks (placed first when triggered), and the selected passages. Generation runs locally via Ollama using 4-bit quantization (`Q4_K_M`, context window 8,192 tokens, temperature 0.3).
5. **Post-Generation Verification (`L5` & `L7`).** For numeric queries (`L5`), a programmatic *Rule Guard* compares the LLM's conclusion against the deterministic rule output, replacing contradictory conclusions or appending missing key figures. For non-refusal lookup queries (`L7`), a *Self-Verification* pass prompts the same local model to check its draft against the retrieved context and regenerate once if unsupported claims are detected.

### 4.2 QLoRA RAFT Fine-Tuning (`L7-ft`)

We fine-tuned `Qwen2.5-7B-Instruct` using 4-bit QLoRA [16] under the RAFT paradigm [17]. LoRA adapters were attached to all seven linear projection layers (`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`) with rank *r* = 16, α = 32, dropout = 0, learning rate 1×10⁻⁴ (cosine schedule, 5% warmup), weight decay 0.01, max sequence length 4,096 tokens, effective batch size 8, and 3 epochs on the 467/56 train/validation split.

---

## 5. Experiments and Results

### 5.1 Experimental Protocol and Metrics

All final evaluations were executed **once** on the locked 115-query held-out test set on an NVIDIA A100 40 GB GPU (`notebooks/12_test_v3_cuoi_a100.ipynb`). We report:
- **Deterministic Automated Metrics:** Key-fact accuracy (presence of required numeric/threshold facts), gold-passage recall (at least one gold chunk in context), citation accuracy, hallucinated citation rate, false refusal rate (on answerable queries), and median/p90 latency.
- **Blind LLM-as-a-Judge Evaluation (460 judgments):** Following Zheng et al., Claude Opus 5.5 scored all four `L7` systems (`Qwen2.5-7B`, `Qwen2.5-7B RAFT`, `Qwen2.5-3B`, and `Llama-3.1-8B`) blindly on three 1–5 criteria (*Correctness*, *Faithfulness*, *Completeness*) plus a binary *Fabricated Content* flag. Twenty repeated judgments yielded high intra-judge stability (weighted κ = 0.96 / 0.92 / 0.94).
- **Human Blind Validation (`test_v3`):** Two authors independently blind-scored a stratified sample of 40/115 `L7`/`L7-ft` responses (20 each, labels hidden, no prior calibration) using the identical rubric.
- **Statistical Testing:** Paired 95% confidence intervals were computed via bootstrap (5,000 resamples); two-sided *p*-values used paired bootstrap differences for automated metrics and sign tests for ordinal judge scores, with Holm correction across multiple comparisons.

### 5.2 RQ1: Component-by-Component Ablation (`Qwen2.5-7B`)

Table 2 and Figure 3 summarize the eight-stage ablation study on `Qwen2.5-7B-Instruct`.

**Table 2.** Controlled ablation study on `Qwen2.5-7B-Instruct` over the 115-query held-out test set (%, except latency in seconds).

| Config | Added Component | Key-Fact Acc | Gold Recall | Citation Acc | Hallucinated Cit. | False Refusal | p50 (s) | p90 (s) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `L0` | Base LLM only | 34.9 | 0.0 | 0.0 | 0.0 | 5.1 | 1.8 | 3.6 |
| `L1` | + Dense retrieval | 49.5 | 49.6 | 37.6 | 7.8 | 22.2 | 2.7 | 4.2 |
| `L2` | + Hybrid retrieval (BM25 + RRF) | 46.7 | 64.3 | 51.4 | 4.3 | 21.2 | 2.7 | 4.3 |
| `L3` | + Cross-encoder reranking | 45.3 | 74.8 | 59.6 | 7.0 | 14.1 | 3.1 | 4.7 |
| `L4` | + Rule engine | 60.8 | 73.9 | 61.9 | 10.4 | 15.2 | 3.4 | 4.5 |
| `L5` | + Rule guard | 61.6 | 73.9 | 63.5 | 10.4 | 16.2 | 3.2 | 4.8 |
| `L6` | + Retrieval grader (CRAG) | 61.8 | **80.9** | **67.2** | 12.2 | **8.1** | 4.5 | 6.4 |
| `L7` | + Self-verification | 60.8 | 80.0 | 66.7 | 12.2 | 9.1 | 5.1 | 8.8 |

![Figure 3: Ablation trajectory across L0 to L7 with 95% bootstrap CIs](../../docs/luan_van/figures/hinh_5_1.png)
*Figure 3. Key-fact accuracy, citation accuracy, and gold-passage recall across `L0`–`L7` on the 115-query held-out test set (error bars denote 95% bootstrap confidence intervals, 5,000 resamples).*

After Holm correction across 21 pairwise comparisons, five step-wise gains remain statistically significant at α = 0.05:
- `L0 → L1` (dense retrieval): gold recall +49.6 pp (*p*_Holm < 0.001) and citation accuracy +37.6 pp (*p*_Holm < 0.001).
- `L1 → L2` (hybrid BM25 + RRF): gold recall +14.8 pp (*p*_Holm = 0.015) and citation accuracy +13.9 pp (*p*_Holm = 0.029).
- `L3 → L4` (rule engine): key-fact accuracy +15.5 pp (*p*_Holm = 0.034; raw *p* = 0.002), driven by calculation queries jumping from 54.3% to 88.6% while lookup queries remained unchanged (38.2% vs. 38.7%).

Reranking (`L2 → L3`) increased recall by +10.4 pp (raw *p* = 0.014, *p*_Holm = 0.210), and the retrieval grader (`L5 → L6`) lifted recall by +7.0 pp (raw *p* = 0.056) while halving false refusals from 16.2% to 8.1% by re-selecting up to 5 passages from 15 candidates (nearly 90% of queries were labeled *ambiguous*, triggering rewrites on only 5.2% of cases). In contrast, **self-verification (`L6 → L7`) produced no measurable gain** (±1.0 pp across all metrics) while increasing p90 latency from 6.4 s to 8.8 s.

### 5.3 RQ2: Cross-Backbone Replication

To verify whether component gains generalize across model families and sizes, we replicated `L0`, `L5`, and `L7` on `Qwen2.5-3B-Instruct` and `Llama-3.1-8B-Instruct` (Table 3).

**Table 3.** Blind LLM-as-a-Judge scores at `L7` across three base models and the RAFT fine-tuned model (115 queries, 1–5 scale).

| System | Correctness | Faithfulness | Completeness | Fabricated Content (%) | Correctness ≥ 4 (%) | Hallucinated Cit. (%) | False Refusal (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Qwen2.5-3B` (`L7`) | 2.90 | 2.92 | 2.76 | 52 | 37 | 10.4 | 12.1 |
| `Llama-3.1-8B` (`L7`) | 2.98 | 3.28 | 2.76 | 38 | 40 | 11.3 | 13.1 |
| `Qwen2.5-7B` (`L7`) | 3.25 | 3.30 | 2.99 | 43 | 45 | 12.2 | **9.1** |
| **`Qwen2.5-7B RAFT` (`L7-ft`)** | **3.51** | **3.88** | **3.20** | **25** | **51** | **4.3** | 22.2 |

Gains from retrieval and the rule engine (`L0 → L5`) replicated strongly across all three models: key-fact accuracy converged to 60.3%–63.9% at `L5` despite wide gaps at `L0` (9.5% on 3B, 14.1% on 8B, 34.9% on 7B). However, the retrieval grader depended on instruction-following capacity: `Qwen2.5-3B` produced invalid JSON on **110 of 115 queries**, silently degrading to top-ranked reranker output. Under blind judging, `Qwen2.5-7B` significantly outperformed `Qwen2.5-3B` (−0.36, *p* = 0.0013, *p*_Holm = 0.004); the margin over `Llama-3.1-8B` (−0.27) did not reach significance (*p* = 0.076).

### 5.4 RQ3: Effect of RAFT Fine-Tuning (`L7` vs. `L7-ft`)

Figure 4 visualizes blind judge performance and the core hallucination–refusal trade-off introduced by RAFT fine-tuning.

![Figure 4: Blind LLM-as-a-Judge scores and RAFT hallucination vs. false refusal trade-off](../../docs/luan_van/figures/hinh_5_2.png)
*Figure 4. (a) Mean blind LLM-as-a-Judge scores across four systems at `L7` (115 queries, 95% bootstrap CIs). (b) Trade-off introduced by RAFT fine-tuning (`L7-ft` vs. `L7`): fabricated content and hallucinated citations fall substantially while false refusals rise.*

Across 115 queries, `L7-ft` beat `L7` on 36 queries, tied on 62, and lost on 17 (+0.26 correctness, 95% CI [0.08, 0.44], sign test *p* = 0.0127, *p*_Holm = 0.025). Fabricated content dropped from 43.5% to 25.2% (−18.3 pp), and hallucinated citations fell from 12.2% to 4.3% (−7.8 pp). On the 40 calculation queries, both models scored near ceiling (4.78 vs. 4.80) because of the rule engine. All meaningful separation occurred on the **75 real student questions**, where faithfulness rose from 2.63 to 3.53 and fabrication fell from 61% to 32%.

Two critical negative/trade-off observations emerged:
1. **Elevated False Refusal.** False refusals rose from 9.1% to 22.2%, concentrated on procedural queries (18.8% → 62.5%) and lookup queries (15.4% → 25.6%). Many partial answers ended with *"quy chế hiện có không nêu..."*, likely echoing the 291 partial-answer training templates.
2. **Grounding, Not Memorization.** Without retrieval, `L0-ft` dropped to **12.9%** key-fact accuracy—well below the base model's **34.9%** (`L0`). This confirms that RAFT taught the model to rely on provided documents rather than memorizing regulatory content in its weights.

### 5.5 Human Blind Validation on `test_v3`

On the stratified 40-item subset (20 `L7`, 20 `L7-ft`), the two human raters achieved moderate inter-annotator agreement (quadratic weighted κ = 0.52 / 0.50 / 0.44; Spearman ρ = 0.60 / 0.56 / 0.58; within-±1 correctness agreement 72.5%). Against LLM-as-a-Judge, Rater 2 achieved strong agreement (κ = 0.76 / 0.64 / 0.56; ρ = 0.80 / 0.69 / 0.70; within-±1 agreement 85.0%), while the mean of both human raters correlated strongly in rank order (ρ = 0.79 / 0.67 / 0.72; κ = 0.60 / 0.48 / 0.45; within-±1 agreement 75.0%). Lower raw κ reflected an uncalibrated leniency shift (mean correctness: Rater 1 = 4.33, Rater 2 = 3.60, LLM Judge = 3.20). Crucially, **both independent human raters confirmed the same direction as the LLM judge**: `L7-ft` outperformed `L7` on correctness (4.35 vs. 4.30; 3.65 vs. 3.55) and faithfulness (4.65 vs. 4.40; 3.90 vs. 3.80), while scoring slightly lower on completeness (4.25 vs. 4.40; 3.55 vs. 3.80).

### 5.6 Diagnostic Error Analysis

Separating retrieval success from generation quality on the 65 lookup and procedural queries reveals that **generation—not retrieval—is the primary remaining bottleneck**: `L7` retrieved the gold passage on 54/65 queries yet scored ≥ 4 on only 12 (mean 2.63; 33/54 flagged for fabrication). With the same retriever, `L7-ft` hit 55/65 gold passages, reduced fabrication to 17/55, and reached mean correctness 2.91 (14/55 ≥ 4).

Remaining failure modes fell into four categories:
1. **Retrieval Misses (23/115 queries at `L7`):** 10 wrong documents (typically colloquial descriptions failing to match formal terminology, e.g., *"vắng khai giảng"* vs. *"không chấp hành điều động, phân công"*), 9 correct document but wrong article, and 4 correct article but wrong clause.
2. **Over-Refusal on General Clauses (`L7-ft`):** When students asked about specific situations (e.g., deferring a *swimming* exam in summer semester), `L7-ft` refused because the text stated general exam deferral rules without mentioning swimming specifically.
3. **Same-Context Self-Verification:** Regenerated drafts (20/56 checked at `L7`, 13/44 at `L7-ft`) checked against the *same* retrieved context and therefore repeated errors caused by retrieval misses or flattened PDF tables.
4. **PDF Table Flattening and Minor Rule-Engine Edge Cases:** Three tables corrupted during extraction were only discovered during manual reference checks; additionally, the rule engine occasionally required GPA input even when no downgrade condition was triggered.

---

## 6. Discussion, Limitations, and Reproducibility

### 6.1 Practical Implications

Our findings support a pragmatic engineering recommendation for deploying local 7B regulation assistants: **keep hybrid retrieval, cross-encoder reranking, and the deterministic rule engine; keep CRAG only when the backbone reliably emits structured JSON; and omit same-context self-verification** to save ~2.4 s p90 latency without hurting quality. At its current performance on real student questions (2.83/5 correctness), the system is best positioned as a **citation-grounded lookup assistant** linking users directly to original PDF pages, rather than an autonomous advisor.

### 6.2 Limitations

- **Sample Size and Single Run.** The 115-query test set yields wide confidence intervals (~±9 pp for automated metrics), and each configuration was run once at temperature 0.3.
- **Same-Family LLM Assistance.** Reference drafting, RAFT data distillation, and LLM-as-a-Judge all used Claude Opus, creating potential stylistic preference bias. We mitigated this by pairing judge scores with deterministic automated metrics and our 40-item dual blind human validation.
- **Incomplete Corpus and Single Institution.** Sixty low-confidence scanned pages (mostly tuition refunds) were excluded, and un-audited PDF tables may retain extraction defects. Results cover regulations of one university (TDTU).
- **Single-Pass Calibration Gap.** Our dual human validation did not include a pre-scoring calibration step or external raters outside the research team.

### 6.3 Data and Code Availability

Following the Papers With Code / NeurIPS ML Code Completeness Checklist, all reproducible artifacts are released publicly under the MIT License:
- **Code, Corpus, Rules, and Evaluation Suite:** `https://github.com/DongKhoiDev/tdtu-student-assistant` (includes 32 public TDTU PDFs, 953 chunks in `data/processed/chunks.json`, 40 calculation queries in `data/eval/test_v2_calc.jsonl`, `configs/academic_rules.yaml`, 245 pytest unit tests, Colab notebooks for training/evaluation/demo, and full CSV result tables in `docs/evaluation/test_v3/`).
- **Fine-Tuned Model Weights (RAFT r15):** `https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora`.
- **Privacy Note:** Verbatim student forum questions are withheld to protect student privacy; the locked 115-query test set integrity is recorded via SHA-256 (`b8c67762feeb403e`).

---

## 7. Conclusion

We presented a local 4-bit Neuro-Symbolic Corrective RAG system combining hybrid retrieval, cross-encoder reranking, deterministic rule-based reasoning, corrective grading, and QLoRA RAFT fine-tuning for Vietnamese university regulation QA. Controlled ablations on a locked 115-query held-out test set demonstrate that retrieval and deterministic rules deliver large, statistically significant, and cross-backbone reproducible gains, while RAFT fine-tuning significantly reduces fabricated content and hallucinated citations at the cost of increased false refusals. Future work should prioritize reducing over-refusal in partial-answer training templates, replacing same-context self-verification with independent claim-level retrieval verification, improving OCR/table extraction, conducting calibrated multi-rater human evaluation, and validating generalization on public Vietnamese legal QA benchmarks such as ALQAC.

---

## References

[1] A. Vaswani et al., "Attention is all you need," in *Advances in Neural Information Processing Systems (NeurIPS)*, 2017.

[2] Qwen Team, "Qwen2.5 technical report," *arXiv preprint arXiv:2412.15115*, 2024.

[3] A. Grattafiori et al., "The Llama 3 herd of models," *arXiv preprint arXiv:2407.21783*, 2024.

[4] Z. Ji et al., "Survey of hallucination in natural language generation," *ACM Computing Surveys*, vol. 55, no. 12, 2023.

[5] P. Lewis et al., "Retrieval-augmented generation for knowledge-intensive NLP tasks," in *Advances in Neural Information Processing Systems (NeurIPS)*, 2020.

[6] Y. Gao et al., "Retrieval-augmented generation for large language models: A survey," *arXiv preprint arXiv:2312.10997*, 2023.

[7] V. Karpukhin et al., "Dense passage retrieval for open-domain question answering," in *Proc. EMNLP*, 2020.

[8] BKAI Foundation Models, "vietnamese-bi-encoder," Hugging Face model card. Available: `https://huggingface.co/bkai-foundation-models/vietnamese-bi-encoder`

[9] S. Robertson and H. Zaragoza, "The probabilistic relevance framework: BM25 and beyond," *Foundations and Trends in Information Retrieval*, vol. 3, no. 4, 2009.

[10] G. V. Cormack, C. L. A. Clarke, and S. Büttcher, "Reciprocal rank fusion outperforms Condorcet and individual rank learning methods," in *Proc. SIGIR*, 2009.

[11] BAAI, "bge-reranker-v2-m3," Hugging Face model card. Available: `https://huggingface.co/BAAI/bge-reranker-v2-m3`

[12] S.-Q. Yan et al., "Corrective retrieval augmented generation," *arXiv preprint arXiv:2401.15884*, 2024.

[13] A. Asai et al., "Self-RAG: Learning to retrieve, generate, and critique through self-reflection," in *Proc. ICLR*, 2024.

[14] T. Dettmers et al., "QLoRA: Efficient finetuning of quantized LLMs," in *Advances in Neural Information Processing Systems (NeurIPS)*, 2023.

[15] T. Zhang et al., "RAFT: Adapting language model to domain specific RAG," *arXiv preprint arXiv:2403.10131*, 2024.

[16] L. Zheng et al., "Judging LLM-as-a-judge with MT-Bench and Chatbot Arena," in *Advances in Neural Information Processing Systems (NeurIPS)*, 2023.

[17] S. Dhuliawala et al., "Chain-of-verification reduces hallucination in large language models," *arXiv preprint arXiv:2309.11495*, 2023.

[18] J. Cohen, "Weighted kappa: Nominal scale agreement provision for scaled disagreement or partial credit," *Psychological Bulletin*, vol. 70, no. 4, pp. 213–220, 1968.

[19] T. Ma et al., "REBot: Academic regulation advisory chatbot at Can Tho University," 2025.

[20] L. Nguyen and T. Quan, "URAG: Implementing a unified hybrid RAG for university admissions," 2025.
