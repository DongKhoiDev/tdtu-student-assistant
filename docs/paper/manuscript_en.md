# Neuro-Symbolic Corrective RAG and RAFT Fine-Tuning for Vietnamese University Regulatory Question Answering: A Controlled Ablation Study

**Nhut Dong Khoi Tran¹**, **Quoc Bao Nguyen¹**, and **Phuoc Tran¹\***

¹ Natural Language Processing and Knowledge Discovery Research Group, Faculty of Information Technology, Ton Duc Thang University, Ho Chi Minh City, Vietnam

\* Corresponding author: Phuoc Tran (e-mail: tranthanhphuoc@tdtu.edu.vn)

---

## Abstract

University academic and student-affairs regulations span dozens of formal documents structured into hierarchical articles and numeric thresholds. When students submit informal questions about GPAs, academic warnings, scholarships, or graduation downgrades, standalone large language models (LLMs) frequently miscalculate thresholds and fabricate citations. We present a locally deployable neuro-symbolic Corrective Retrieval-Augmented Generation (CRAG) framework with Retrieval-Augmented Fine-Tuning (RAFT) built around 4-bit Qwen2.5-7B-Instruct via Ollama over 32 official Ton Duc Thang University regulatory PDFs (953 article-level chunks). The pipeline combines colloquial query expansion, hybrid BM25Okapi and dense retrieval fused via Reciprocal Rank Fusion, cross-encoder reranking (bge-reranker-v2-m3), a deterministic YAML rule engine with post-generation verification across eight calculation tasks, a prompted CRAG retrieval grader with query rewriting, and self-verification. We evaluate an eight-stage cumulative ablation (L0–L7), two additional backbones (Qwen2.5-3B, Llama-3.1-8B), and QLoRA RAFT fine-tuning (L7-ft) in a single locked run on a leakage-controlled benchmark of 115 queries (75 anonymized real student forum questions, 40 independently computed calculation queries; SHA-256 locked). Paired bootstrap tests with Holm–Bonferroni correction confirm significant gains from dense retrieval (recall +49.6 percentage points [pp], citation +37.6 pp, $p_{\text{adj}} < 0.001$), hybrid fusion (recall +14.8 pp, $p_{\text{adj}} = 0.015$; citation +13.9 pp, $p_{\text{adj}} = 0.029$), and the deterministic rule engine (key-fact +15.5 pp, $p_{\text{adj}} = 0.034$; numeric calculation accuracy 54.3% [19/35] to 88.6% [31/35]), while reranking shows positive unadjusted trends (+10.4 pp recall, $p = 0.014$, $p_{\text{adj}} = 0.210$). Retrieval and rule-engine gains generalize across all three backbones, whereas CRAG grading fails JSON formatting on 110/115 queries with Qwen2.5-3B and same-context self-verification increases p90 latency (6.4 s to 8.8 s) without accuracy gains. Blind LLM-as-a-Judge scoring (460 outputs; corroborated on ordinal ratings by dual blind human scoring on 40 outputs, Spearman $\rho = 0.79$) shows that RAFT (L7-ft) improves correctness over base L7 (3.51 vs. 3.25; $p_{\text{adj}} = 0.025$), raises ordinal faithfulness (3.88 vs. 3.30), and reduces deterministic hallucinated citations (12.2% to 4.3%, $p = 0.025$), alongside lower judge-flagged fabrication (43.5% to 25.2%, though binary human–judge $\kappa = 0.17$–$0.39$) and higher false refusals (9.1% to 22.2%). Code, corpus, calculation benchmark, and LoRA weights are openly released.

**Keywords:** Retrieval-Augmented Generation; Corrective RAG; Neuro-Symbolic Reasoning; Retrieval-Augmented Fine-Tuning; Vietnamese NLP; University Regulatory Question Answering; Ablation Study.

---

## 1. Introduction

Higher-education institutions regulate academic progression, scholarships, conduct assessment, examinations, tuition refunds, and graduation criteria through heterogeneous collections of statutory documents. At Ton Duc Thang University (TDTU), undergraduate students must navigate over thirty distinct regulations, decisions, appendices, and guidelines structured into hierarchical Chapters, Articles, and Clauses. In practice, students rarely formulate inquiries using formal legal terminology; instead, they post colloquial narratives describing personal circumstances on university forums, often combining multiple conditions or asking whether specific grades, retake credits, or disciplinary records trigger academic warnings or graduation downgrades.

Large language models (LLMs) based on the Transformer architecture [1] have demonstrated strong fluency in instruction following, yet deploying standalone models for institutional regulatory advising suffers from well-documented hallucination risks [2]. In this domain, hallucinations manifest in three distinct failure modes: fabricating numeric thresholds or deadlines absent from institutional policy, citing nonexistent or unrelated articles, and committing arithmetic or logical comparison errors even when the governing rule is stated explicitly. Retrieval-Augmented Generation (RAG) [3], [4] mitigates parametric knowledge gaps by grounding generation in dynamically retrieved passages, enabling policy updates without retraining and supplying verifiable article citations.

Despite growing adoption of RAG in Vietnamese legal and higher-education settings [5]–[11], three practical and methodological gaps remain open:

1. Lexical and structural mismatch on real student queries. Informal student wording diverges from statutory phrasing, while institutional regulations contain exact numeric codes (e.g., decision numbers, certificate thresholds, and article identifiers) that dense embeddings alone often miss. Conversely, prior university chatbots frequently evaluate on specialist-authored FAQ pairs or lack explicit leakage controls between development tuning and final testing.
2. Unreliable numeric reasoning inside neural generators. Threshold-based student queries require exact arithmetic (such as computing retake-credit ratios, cumulative grade-point averages, or multi-condition academic warning criteria). Pure neural generation remains error-prone on multi-step boundary checks, yet few regulatory RAG systems integrate deterministic symbolic execution with post-generation verification.
3. Unexamined trade-offs of domain fine-tuning and local multi-stage pipelines. Fine-tuning open-weight models on context-free question–answer pairs can induce memorization that harms retrieval adherence, while multi-stage pipelines (corrective retrieval grading, query rewriting, and self-verification) incur substantial latency and may collapse on smaller local backbones when strict structured output is required. Moreover, privacy constraints around student inquiries favor local execution on modest institutional hardware over commercial cloud APIs.

To address these gaps rigorously, this study designs, implements, and evaluates a fully local neuro-symbolic Corrective RAG and RAFT framework built around a 4-bit quantized 7-billion-parameter model (Qwen2.5-7B-Instruct) [12]. Our investigation is structured around three research questions:

- RQ1 (Component Attribution): How much does each architectural stage—dense retrieval, hybrid sparse–dense fusion, cross-encoder reranking, deterministic rule execution, rule-based output guarding, prompted corrective retrieval grading, and self-verification—contribute to retrieval recall, citation fidelity, key-fact accuracy, false refusals, and latency?
- RQ2 (Cross-Backbone Generalization): Do architectural gains transfer consistently across smaller and alternative open-weight local models (Qwen2.5-3B and Llama-3.1-8B [13])?
- RQ3 (Retrieval-Aware Fine-Tuning): Does adapting the local generator via QLoRA [14] with Retrieval-Augmented Fine-Tuning (RAFT) [15] improve answer correctness and faithfulness over the prompted base model, and what behavioral trade-offs emerge?

The principal contributions of this work are fourfold:

1. Leakage-Controlled Regulatory Benchmark and Corpus: We construct a 953-chunk article-aware regulatory corpus from 32 official TDTU PDFs (with confidence-gated Vietnamese OCR and documented table remediation) alongside a strictly partitioned, privacy-anonymized benchmark derived from 871 real student forum questions and 40 independently computed calculation queries, protected by three-layer deduplication and a SHA-256 test lock.
2. Locally Deployable Neuro-Symbolic CRAG Architecture: We integrate hybrid sparse–dense retrieval, cross-encoder reranking, a YAML-driven deterministic rule engine covering eight academic computation tasks with post-generation contradiction checking, and a single-call prompted CRAG retrieval grader adapted to closed-corpus regulatory lookup without web search.
3. Rigorous Controlled Ablation and Honest Reporting of Negative Results: Executing a single locked test run with paired bootstrap confidence intervals, sign tests, Holm–Bonferroni multiple-comparison adjustments, blind LLM-as-a-Judge scoring, and dual independent blind human validation, we separate modules that yield Holm-significant gains (dense retrieval, hybrid BM25–RRF fusion, deterministic rule engine, and RAFT judge correctness) from positive but post-correction non-significant trends (cross-encoder reranking, $p_{\text{adj}} = 0.210$–$0.230$), and we document three negative or cautionary findings: context-free supervised fine-tuning degrades RAG accuracy (−12.4 pp, $p = 0.003$), same-context self-verification fails to improve accuracy while adding tail latency, and prompted CRAG grading breaks JSON formatting on a 3B backbone (110/115 failures).
4. Open-Science Reproducibility: Following machine-learning reproducibility standards, we publicly release the complete codebase, 32 source regulatory PDFs, 953 processed chunks, 40 calculation test cases, evaluation scripts, aggregate tables, and fine-tuned QLoRA adapter weights under the MIT license.

The remainder of this paper is organized as follows. Section 2 reviews related literature and positions our system against prior Vietnamese university chatbots. Section 3 details corpus construction, anonymization, and leakage-controlled data splits. Section 4 describes the proposed neuro-symbolic CRAG pipeline and RAFT fine-tuning methodology. Section 5 outlines the experimental setup, evaluation metrics, and statistical testing protocol. Section 6 presents empirical findings for RQ1–RQ3, dual-human validation, and diagnostic error analysis. Section 7 discusses practical deployment implications, limitations, and future work, and Section 8 concludes the paper.

---

## 2. Related Work

### 2.1 Retrieval-Augmented Generation, Corrective Filtering, and Self-Verification

Retrieval-Augmented Generation conditions autoregressive generation on non-parametric passages retrieved from an external corpus [3], providing a practical defense against parametric hallucinations [2]. Modern modular RAG pipelines [4] commonly pair dense bi-encoder retrieval [16] with lexical sparse retrieval via BM25 [17], merging candidate lists through Reciprocal Rank Fusion (RRF) [18] so that exact statutory identifiers and paraphrased semantics reinforce one another without cross-scale score calibration. Because bi-encoders encode queries and passages independently, a cross-encoder reranker [19]—such as multilingual bge-reranker-v2-m3 [20] built upon BGE M3 [21]—typically rescores top candidates via full query–passage token interaction.

Recent work augments retrieval with explicit verification loops. Corrective RAG (CRAG) [22] introduces a lightweight fine-tuned T5 retrieval evaluator that classifies candidate passages into *Correct*, *Incorrect*, or *Ambiguous* states, refining documents or triggering external web search when local evidence is insufficient. Self-RAG [23] trains a generator to emit special reflection tokens that adaptively trigger retrieval and critique output support. Query rewriting before retrieval has similarly been shown to bridge colloquial queries and formal index vocabulary [24]. Downstream of generation, Self-Refine [25] prompts a single LLM to critique and revise its own draft iteratively, whereas Chain-of-Verification (CoVe) [26] drafts verification questions and answers them independently to curb hallucination. Our architecture adapts CRAG and single-pass self-verification to a closed regulatory setting running entirely on a single quantized 7B model without external web search or separately trained evaluator models, allowing us to empirically test whether prompted grading and same-context self-verification remain effective at the 3B–8B scale.

### 2.2 Neuro-Symbolic Offloading and Retrieval-Aware Fine-Tuning

Even frontier LLMs struggle with exact multi-step arithmetic and conditional thresholds. Program-Aided Language Models (PAL) [27] address this by delegating computation to an external Python interpreter while retaining the LLM for natural-language understanding. In institutional regulation advising, letting an open-weight 7B model synthesize executable code at inference time introduces syntax and semantic failure modes; our system instead encodes official policy thresholds into a versioned YAML rule store executed by unit-tested Python evaluators, then verifies that the neural explanation respects the deterministic conclusion.

To adapt open-weight generators under modest GPU budgets, Low-Rank Adaptation (LoRA) [28] freezes base weights and optimizes low-rank projection updates, while QLoRA [14] quantizes frozen weights to 4-bit NormalFloat (NF4) precision. Critically, domain adaptation can either inject factual knowledge into parameters via context-free QA pairs or teach retrieval-grounding skills. Retrieval-Augmented Fine-Tuning (RAFT) [15] trains models on prompts pairing each question with both oracle passages and distractor passages—plus distractor-only instances—so the model learns to extract citations from relevant evidence while ignoring noise. Our study directly contrasts context-free fine-tuning against RAFT on real Vietnamese regulatory questions and explicitly quantifies the resulting faithfulness–refusal trade-off.

### 2.3 Vietnamese Legal and Higher-Education Question Answering

University regulations share the hierarchical Article–Clause organization of statutory law. In Vietnamese legal QA, Ba et al. [5] combined normalized RRF hybrid retrieval with iterative LLM reranking; Nguyen Quang Duc et al. [29] released open Vietnamese RAG resources including the bi-encoder family adopted in this work [30]; and Pham Thi Xuan Hien et al. [6] built a GPT-4 RAG system over 45,000 legal documents reporting Ragas [31] context recall of 0.847 and user satisfaction of 4.23/5. Existing Vietnamese public benchmarks, however, do not fit university regulatory generation: UIT-ViQuAD 2.0 [32] evaluates extractive reading comprehension on given Wikipedia passages rather than open-corpus retrieval with citations; ALQAC 2023 [33] targets national statutory law (making it a natural candidate for future cross-domain transfer); and the Zalo AI Challenge 2021 legal retrieval set overlaps 80% with the training data of vietnamese-bi-encoder, which would inflate retrieval estimates.

Five recent studies specifically target Vietnamese higher-education advising or admissions:

- REBot [7] (Can Tho University) advises on academic regulations via PhoBERT dense retrieval and topic-partitioned knowledge-graph routing (CatRAG) with FastText intent classification and commercial API generation (gpt-4o-mini/Mistral), reporting 98.89% QA F1 on 1,313 specialist-authored QA pairs.
- URAG [8] (Ho Chi Minh City University of Technology) deploys a two-tier FAQ-plus-document cosine RAG pipeline with local ura-llama-7b, achieving 62.8% accuracy on 500 real admissions questions versus 54.4% for web-enabled GPT-4o, with limited gains on reasoning-intensive queries.
- MARAUS [9] (University of Transport Technology) implements a multi-agent admissions system combining hybrid BM25–dense retrieval, GPT-4o-mini reranking, a score-calculation agent, and citation-presence regeneration via OpenAI APIs, reporting 92% accuracy over 6,079 deployment turns and reducing hallucination from 15% to 1.45% on 100 institutional QA pairs.
- ChatCVHT [10] (Pham Ngoc Thach University of Medicine) avoids generative hallucination entirely by routing queries across eight topics to retrieve pre-written answers from 748 curated student QA pairs, prompting clarification on ~7% of low-confidence queries but sacrificing coverage outside the FAQ bank.
- VietEduFrame [11] (VNU-UET) fine-tunes Vistral-7B and BLOOM (full and LoRA) on ~1,000 GPT-3.5-drafted, human-edited (context, question, answer) triples for university regulations, providing oracle contexts at inference without an end-to-end retriever.

Table 1 summarizes the methodological positioning of our study relative to these systems. Unlike prior work, our study combines local open-weight execution, deterministic symbolic computation with post-generation verification, retrieval-aware RAFT fine-tuning, strict train/dev/test leakage controls, and a full eight-stage cumulative ablation study with multiple-comparison statistical testing and dual-human blind validation.

**Table 1.** Comparative positioning against prior Vietnamese higher-education QA and RAG systems.

| Dimension | REBot [7] | URAG [8] | MARAUS [9] | ChatCVHT [10] | VietEduFrame [11] | This Study |
|---|---|---|---|---|---|---|
| Target domain | Academic regulations | Admissions | Admissions | Academic advising | Academic regulations | Academic & student-affairs regulations |
| Hybrid retrieval & reranking | Dense + KG (no BM25/rerank) | Two-tier FAQ + dense cosine | BM25 + dense + GPT-4o-mini rerank | Topic routing + semantic FAQ | None (oracle context given) | BM25 + dense RRF + cross-encoder rerank |
| Deterministic calculation module | Not described | Not described | Calculation agent (method unspecified) | None | None | Explicit YAML/Python rule engine (8 tasks) |
| Post-generation verification | None | Warning tag only | Citation presence check | N/A (template answers) | None | Rule-based guard + self-verification |
| Local open-weight generator | No (commercial API) | Yes (ura-llama-7b) | No (commercial API) | No LLM generation | Yes (Vistral-7B, BLOOM) | Yes (4-bit Qwen2.5-7B-Instruct) |
| Retrieval-aware fine-tuning | None | None | None | None | Context-given SFT/LoRA | QLoRA RAFT (real retrieved contexts + distractors) |
| Evaluation benchmark | 1,313 specialist QA pairs | 500 real student queries | 6,079 live turns; 100 QA pairs | 748 curated QA pairs | ~1,000 synthetic/edited triples | 115 locked held-out queries (75 real + 40 calc.) |
| Leakage-controlled held-out split | Not specified | Not specified | Not specified | Not specified | Not specified | Yes (3-layer dedup, SHA-256 locked, single run) |
| Component-level ablation | Partial (± KG) | None | Partial (3 configs) | None | Model/LoRA comparison | Full cumulative L0–L7 + 3 backbones + RAFT |

---

## 3. Corpus Construction and Leakage-Controlled Evaluation Benchmark

Because no public benchmark exists for Ton Duc Thang University regulations, we constructed both the regulatory document index and the evaluation/training question splits from scratch with documented quality controls.

### 3.1 Regulatory Corpus, OCR Quality Gating, and Article-Aware Chunking

We collected 32 official PDF regulatory documents from the TDTU Student Information Portal totaling 345 pages across nine thematic groups: academic training and management (5 documents, led by the 2021 *Regulation on Organization and Management of Training*, 25 pages), student affairs and conduct evaluation (3), scholarships and awards (5), code of conduct and discipline (6), examinations and academic integrity (3), foreign-language and IT graduation standards (6), tuition and refunds (2), postgraduate management (1), and administrative office contacts (1).

Text extraction was performed page-by-page using PyMuPDF. Any page containing fewer than 10 characters in its native text layer alongside embedded raster imagery was classified as scanned; 16 of the 32 documents contained scanned pages (171 scanned pages in total, primarily stamped administrative decisions). Scanned pages were processed with Tesseract 5.4 (Vietnamese language pack) at 300 DPI. Because misread digits in fee or score tables cause confident numerical hallucinations, we enforced a strict page-level OCR confidence gate of >= 80 (0–100 scale). This gate retained 111 scanned pages (including 2 manually verified pages) and excluded 60 low-confidence pages, 54 of which belonged to the heavily scanned, multi-table 76-page *Tuition Refund Policy* (where typical OCR confidence fell between 50 and 70).

During reference-answer auditing (Section 3.3), cross-checking against original PDFs revealed three corrupted or excluded tables: (i) the Aptis ESOL conversion table (scanned confidence 77.7, initially dropped), (ii) IT Foundation credit tables with OCR digit errors, and (iii) the student disciplinary violation appendix whose native PDF text layer lost column alignment across violation counts. Before the locked test run, all three tables were rewritten row-by-row into explicit natural-language sentences mapped to column headers and verified against page images, using 2 `verified` OCR pages and 9 `override` text pages. We transparently note that other tables outside the audited queries were not systematically inspected, representing a known corpus limitation.

Extracted text underwent four normalization steps: Unicode NFC normalization (preventing split-diacritic mismatches in BM25 tokenization), cross-line hyphenation repair, removal of control characters and standalone page numbers, and SHA-1 exact-text deduplication of repeated headers and appendix fragments. Because student citations require exact Article and Clause identifiers, we implemented hierarchical article-aware chunking:

1. Regular expressions detect *Chapter* (*Chương*), *Section* (*Mục*), *Article* (*Điều*), and *Clause* (*Khoản*) boundaries. Articles of at most 1,200 characters remain single atomic chunks.
2. Articles exceeding 1,200 characters are split first by clause and then by sentence boundaries with a 150-character overlap; the parent Article heading is prepended to every child chunk so that statutory provenance is preserved even when retrieved in isolation.
3. Unstructured notices, guidelines, and contact directories are split on sentence boundaries under the same 1,200-character limit and 150-character overlap. Chunks shorter than 30 characters are discarded.

The resulting corpus contains 953 chunks: 526 single-article chunks (55.2%), 140 split long-article chunks (14.7%), and 287 size-based chunks (30.1%), with a mean length of 636 characters, median 573 characters, minimum 30, and maximum 1,234 (slightly above 1,200 due to prepended article titles). Each chunk carries structured metadata (`source_doc`, page, chapter, article, clause, `chunk_type`) and deterministic IDs (e.g., `..._dieu17_khoan1`) enabling automated citation and gold-passage verification. All 953 chunks were encoded into 768-dimensional vectors using `bkai-foundation-models/vietnamese-bi-encoder` [29], [30] (batch size 32) in ChromaDB and indexed concurrently with BM25Okapi.

### 3.2 Real Student Questions, Privacy Anonymization, and Anti-Leakage Controls

Author-written evaluation questions often mirror regulatory phrasing and isolate single clauses, artificially inflating retrieval performance. We therefore collected 1,750 raw student posts published on the TDTU Student Forum in October 2026. Before any LLM exposure or annotation, every post passed an automated privacy-anonymization pipeline replacing URLs, emails, phone numbers, 8-digit student IDs, and self-introduced or @-tagged personal names with generic placeholders (`[link]`, `[email]`, `[phone]`, `[student_id]`, `[name]`). Posts still containing capitalized strings suspected of being personal names were flagged for manual review (8 in the test split and 7 in the development split); direct inspection confirmed zero residual personal identifiers (all 15 flags were false positives corresponding to academic majors, course titles, or place names).

Filtering removed 474 exact/truncated duplicates (1,276 remaining), 242 commencement-logistics posts (tickets, gowns, photography), 36 advertisements/off-topic posts, 6 non-questions, 3 length outliers (< 25 or > 1,500 characters; 989 remaining), 112 items overlapping with an earlier exploratory v2 diagnostic split (76 queries, 7 near-duplicates, and 33 flagged discards; 877 remaining), and 6 merged near-duplicates, yielding a clean pool of 871 real student questions.

During early prototyping, we had built a template-generated synthetic set of 1,500 QA pairs (1,050/225/225 split), but diagnostic auditing uncovered fatal leakage: the entire synthetic set contained only 64 unique answers, and an early fine-tuning validation split overlapped training questions on 233/278 rows. We completely discarded all synthetic data and instituted a three-layer anti-leakage protocol for the v3 splits:

1. Character 3-gram Jaccard filtering: Pairs with Jaccard similarity >= 0.70 were deduplicated within the pool; a stricter cross-split threshold (>= 0.50) removed any candidate near-duplicate across the held-out test, development, exploratory v2, and RAFT fine-tuning sets.
2. Semantic embedding audit: Computing dense cosine similarities across splits verified a maximum cross-split cosine similarity of 0.76 (well below the 0.85 near-duplicate threshold).
3. Cryptographic test lock: Using a fixed random seed (20261103), we sampled 75 real test questions and 60 development questions from the 871-question pool and recorded the SHA-256 digest of the locked test questions (`b8c67762feeb403e`, first 16 hex digits), verified prior to the final experimental execution. All prompt tuning, CRAG threshold adjustments, and RAFT refusal-cap selection used exclusively the 60-query development set.

### 3.3 Reference Answers, Calculation Benchmark, and RAFT Training Corpus

Each question was categorized into one of five operational types: *Lookup* (factual policy conditions, limits, or deadlines), *Calculation* (numeric computation or threshold evaluation), *Procedural* (administrative workflow, forms, or responsible office), *Out-of-scope* (unaddressed by the 32-document corpus, requiring refusal and office referral), and *Ambiguous* (missing context requiring conditional answers or clarification).

Reference answers and gold-passage IDs for the 75 real held-out test questions were produced through a four-pass human-in-the-loop protocol: (1) drafting structured answers (direct conclusion, figures, verbatim citations) via Claude Opus from retrieved passages following author-authored guidelines; (2) automated verbatim quote verification rejecting any draft whose quoted spans did not appear verbatim in the cited chunk; (3) independent cross-model auditing against the full corpus and source PDFs, which revised 26/75 answers, reclassified 12 items, and identified the three corrupted tables described in Section 3.1; and (4) direct author audit of all 26 revised answers plus 10 randomly sampled unrevised answers (36/75 total) against original PDFs. The manual audit yielded a 94.4% pass rate (34/36: 10/10 unrevised and 24/26 revised), identifying one erroneous reference (`t3_R463`, concerning Aptis ESOL applicability to the 2024 cohort when the indexed 2023 decision covered cohorts through 2022) and one ambiguous edge case (`t3_R439`, regarding whether multiple retakes of the same course accumulate retake credits). To preserve test-set lock integrity, references were not modified post-run, and this small reference noise (1–2/115 queries) is accounted for in our limitations.

Because real forum questions rarely specify complete numerical parameters (only 2/75 real test questions were fully specified calculation tasks), we authored a complementary benchmark of 40 calculation queries covering six statutory domains: graduation-rank downgrade (12, Article 31), academic warning (8, Article 17), semester GPA and academic standing (8, Clause 4 Article 27 & Table 3 Article 26), target GPA forecasting (6, Clause 3 Article 27), numeric-to-letter grade conversion (4, Table 1 Article 24), and conduct score classification (2, Article 11 of the Conduct Evaluation Regulation). Crucially, ground-truth answers were generated by an independent reference implementation of the written regulations—never by calling the system's rule engine—and discrepancies were preserved as rule-engine errors; all 40 items underwent manual review and verbatim citation checking.

From the remaining 732 leakage-free real student questions (excluding test, dev, exploratory v2, near-duplicates, and deterministic rule-engine out-of-range rejections), we constructed the RAFT fine-tuning corpus using the system's own retrieval pipeline (5 passages per query, plus rule-engine output on 24 triggered queries). Labeling yielded 118 complete answers, 334 partial answers, and 280 unanswerable items (7 complete/partial drafts failing verbatim quote checks were dropped). Following RAFT [15], 20% of answerable queries received distractor-only contexts drawn from unrelated documents paired with a standard refusal target. Because capping total refusal targets at 30% caused 45.9% false refusals on the development set, we capped total refusal targets at <= 15%, yielding 523 RAFT samples split strictly by question into 467 training and 56 validation instances (78/523 = 14.9% refusal targets overall: 58 insufficient-context and 20 distractor-only). Table 2 and Figure 1 summarize all dataset splits and RAFT corpus proportions.

**Table 2.** Overview of evaluation and fine-tuning splits constructed from 871 real student questions and 40 calculation queries.

| Split | Size | Composition | Gold Passages (Avg./Q) | Methodological Role |
|---|---|---|---|---|
| Held-out test (real) | 75 | 45 lookup, 20 procedural, 2 calc., 6 out-of-scope, 2 ambiguous | 75/75 (2.7) | Locked final evaluation (single run) |
| Held-out test (calc.) | 40 | 12 downgrade, 8 warning, 8 GPA, 6 forecast, 4 conversion, 2 conduct | 40/40 (1.7) | Locked final evaluation of numeric reasoning |
| Development set | 60 | 32 lookup, 15 procedural, 2 calc., 8 out-of-scope, 3 ambiguous | 52/60 (2.0) | Prompt, CRAG grader, and RAFT model selection |
| Exploratory v2 set | 76 | Real student questions (pre-v3 diagnostic pool) | — | Early error analysis only (excluded from final claims) |
| RAFT training / val | 467 / 56 | 117 complete, 328 partial, 58 insufficient refusal, 20 distractor-only refusal | Retrieved top-5 | QLoRA fine-tuning and loss monitoring |

![Figure 1](fig1_dataset_raft.png)
*Figure 1.* Dataset composition across evaluation and fine-tuning splits. (a) Distribution of the five question types in the locked held-out test set (75 real student questions plus 40 calculation queries) and the 60-question development set. (b) Breakdown of the 523-sample RAFT corpus (467 train / 56 validation) showing the 14.9% refusal-target cap tuned on the development set.

---

## 4. Proposed Neuro-Symbolic Corrective RAG and RAFT Framework

### 4.1 System Overview and Adaptations from Standard CRAG

Figure 2 illustrates the end-to-end seven-stage architecture. Every neural component within an experimental configuration shares the same locally served quantized LLM via Ollama, ensuring that student queries never leave institutional infrastructure. Each module is independently toggleable, defining the cumulative ablation ladder (L0–L7) evaluated in Section 6.

![Figure 2](fig2_architecture.png)
*Figure 2.* End-to-end architecture of the proposed neuro-symbolic Corrective RAG pipeline. Grey blocks denote deterministic programmatic modules; shaded blue blocks denote local LLM invocations. Italic tags (L1–L7) indicate the cumulative ablation stage at which each module enters.

While inspired by Corrective RAG [22], our framework introduces four deliberate architectural adaptations tailored to institutional regulatory advising:

1. Prompted local evaluator instead of fine-tuned T5: Because labeled passage-relevance data for TDTU regulations were unavailable, passage grading is performed via structured JSON prompting of the local 7B backbone.
2. Closed-corpus query rewriting instead of web search: Institutional policy answers must originate solely from official university documents; when evidence is graded *Insufficient*, the system rewrites the query using formal regulatory terminology and re-retrieves locally rather than querying the open web.
3. Omission of decompose-then-recompose strips: To preserve article-clause integrity and minimize local inference latency, intact retrieved chunks (up to 5 passages / 6,000 characters) are passed directly to the generator.
4. Neuro-symbolic calculation and post-generation verification: We wrap the retrieval–generation core with a pre-retrieval deterministic rule engine (L4) and dual post-generation verification (L5 rule guard for numeric queries; L7 self-verification for non-refusal lookup queries).

### 4.2 Deterministic Rule Engine and Post-Generation Rule Guard

Numeric policy questions follow exact institutional formulas and multi-condition rules. Rather than prompting an LLM to generate executable code at inference time [27], our deterministic rule engine separates regulatory parameters from logic across three subcomponents:

1. Externalized YAML rule store (`configs/academic_rules.yaml`): Encodes all numeric thresholds, conversion tables, classification tiers, and governing Article/Clause references so policy revisions require configuration edits rather than code changes or retraining.
2. Intent detection and parameter extraction: Keyword rules and regular expressions identify which of the eight academic calculation tasks applies (Table 3) and extract numeric arguments (cumulative GPA, semester GPA, conduct score, retaken credits, total program credits, and disciplinary sanction level).
3. Deterministic Python computation: Task-specific functions compute intermediate values, evaluate statutory thresholds, and emit a structured context block labeled as deterministic calculation output. For example, graduation-rank downgrade evaluation computes the retake-credit percentage:

$$\text{Retake Ratio} = \frac{\text{Retaken Credits}}{\text{Total Program Credits}} \times 100\% \tag{1}$$

and evaluates it against the 5% statutory ceiling alongside disciplinary sanctions (university-level warning or higher) under Article 31 (Table 4) of the 2021 Training Regulation.

Two boundary safeguards govern rule-engine routing. First, if extracted parameters violate valid domains (e.g., GPA > 10 on the 10-point scale or > 4 when explicitly specifying the 4-point scale, retaken credits exceeding total credits, or conduct score outside 0–100), the system short-circuits retrieval and generation to return a deterministic validation notice directly. Second, if a decisive parameter is missing (e.g., total program credits omitted), the rule engine produces conditional branches flagged as uncertain parameters so the LLM explains each case and asks the student to clarify.

For valid calculation queries, the rule engine's structured output is prepended ahead of retrieved regulatory passages so the LLM produces a fluent explanation grounded in full article text. Downstream, the post-generation Rule-Based Output Guard (L5) inspects the generated response against the deterministic calculation: if the neural conclusion contradicts the deterministic verdict, the entire draft is replaced (`replace`) with the deterministic explanation; if the verdict aligns but omits a primary computed figure (accepting decimal comma/dot equivalence within a 0.01 rounding tolerance), the missing figure is appended (`append`); otherwise the draft is kept (`keep`). When parameters are flagged uncertain, the guard refrains from overriding conditional conclusions.

**Table 3.** Academic calculation tasks supported by the deterministic rule engine (`configs/academic_rules.yaml`).

| Task Type | Representative Student Inquiry | Governing Regulatory Basis |
|---|---|---|
| Graduation-rank downgrade | Retook 7/140 credits, reprimanded once; is rank downgraded? | Art. 31 (Table 4), Training Regulation (2021) |
| Academic warning | Does a low semester GPA trigger an academic warning? | Art. 17, Training Regulation (2021) |
| Academic-incentive scholarship | Which scholarship tier matches given GPA and conduct score? | Scholarship & Student Support Guidelines |
| Grade scale conversion | What letter grade corresponds to a score of 7.5? | Art. 24 (Table 1), Training Regulation (2021) |
| Conduct classification | What standing corresponds to 78 conduct points? | Art. 11, Conduct Evaluation Regulation |
| GPA & academic standing | Compute weighted GPA and rank from course grades and credits | Art. 24, Art. 26 (Table 3), Cl. 4 Art. 27, Training Reg. |
| GPA formula lookup | How is cumulative GPA calculated across retakes/waivers? | Art. 24 & Cl. 3–4 Art. 27, Training Regulation |
| Target GPA forecasting | What next-semester GPA is needed to reach a target standing? | Art. 24 & Cl. 3 Art. 27, Training Regulation |

### 4.3 Hybrid Retrieval and Cross-Encoder Reranking

To bridge informal student language and statutory text, incoming queries first undergo lightweight lexical expansion via a hand-curated mapping table translating colloquial phrases into regulatory equivalents (e.g., *"bị đuổi học"* $\rightarrow$ *"buộc thôi học"* [academic dismissal]). Retrieval then proceeds in four stages:

1. Dense retrieval (L1): The expanded query is embedded into $\mathbb{R}^{768}$ using vietnamese-bi-encoder [30] and matched via cosine similarity against the ChromaDB index.
2. Sparse lexical retrieval (L2): BM25Okapi [17] scores each passage $D$ against query tokens $Q = (q_1, \dots, q_n)$:

$$\text{BM25}(D, Q) = \sum_{i=1}^{n} \text{IDF}(q_i) \cdot \frac{f(q_i, D)(k_1 + 1)}{f(q_i, D) + k_1 \left(1 - b + b \frac{|D|}{\text{avgdl}}\right)} \tag{2}$$

with standard defaults $k_1 = 1.5$ and $b = 0.75$. Our tokenizer preserves regulatory document codes (e.g., `22/QĐ-TDTU`) and compounds key academic terms, while indexing document titles alongside Article and Clause headers so explicit article citations match exactly.

3. Reciprocal Rank Fusion (L2): Dense and sparse rankings are merged via RRF [18]:

$$\text{RRF}(d) = \frac{w_{\text{dense}}}{k + \text{rank}_{\text{dense}}(d)} + \frac{w_{\text{sparse}}}{k + \text{rank}_{\text{sparse}}(d)} \tag{3}$$

using $k = 60$ and equal weights $w_{\text{dense}} = w_{\text{sparse}} = 0.5$, eliminating score-scale calibration across cosine and BM25 outputs.

4. Cross-encoder reranking and topic filtering (L3): The top 20 RRF candidates are rescored by `BAAI/bge-reranker-v2-m3` [20], [21]. Because multiple regulations share overlapping phrases (e.g., *"no disciplinary action from reprimand upward"* appears in commendation letters, scholarships, and graduation criteria), a deterministic cross-topic filter discards chunks from confusable off-topic documents when the query exhibits an unambiguous domain signal (graduation, academic warning, scholarship, or temporary leave), falling back to the unfiltered ranking if no passage survives.

### 4.4 Prompted CRAG Retrieval Grader, Query Rewriting, and Self-Verification

Without retrieval grading (L1–L5), the generator receives the top 5 reranked passages verbatim, risking both missed gold passages ranked 6–15 and distracting near-topic noise. At stage L6, the top 15 reranked candidates—each condensed to ~700 characters combining the passage header with the highest query-overlap window—are graded in a single deterministic LLM call (temperature = 0) to contain local latency. The grader emits JSON assigning each passage a label (*Relevant*, *Partially Relevant*, or *Irrelevant*), an overall coverage verdict (*Sufficient*, *Partial*, or *None*), and any missing details.

A programmatic decision table maps these structured labels to three operational tiers: *Sufficient* (at least one *Relevant* passage and *Sufficient* coverage), *Uncertain* (at least one *Relevant* passage, or *Partially Relevant* with non-*None* coverage), and *Insufficient* (otherwise), with malformed JSON gracefully reverting to the top-5 reranked list. Crucially, development-set diagnostics revealed that allowing a 7B model to prune high-ranked passages occasionally discarded gold articles ranked 1–3, depressing recall. In the final architecture, the top 3 reranked passages are unconditionally preserved, and the grader acts strictly as a recall-expanding selector that promotes lower-ranked *Relevant* and *Partially Relevant* passages up to a cap of 5 passages (6,000 characters total). Only when graded *Insufficient* does the system invoke a single-pass query rewrite (5–15 words preserving numeric values in statutory terminology), re-retrieve, and retain the better-graded candidate set. Stage L6 also activates topic-specific system instructions for four high-error domains (graduation, academic warning vs. dismissal, scholarships, and leave/withdrawal) that highlight common conceptual confusions without hardcoding thresholds, preserving the corpus as the single source of truth.

At stage L7, non-calculation, non-refusal drafts undergo a single-pass Self-Verification check inspired by Self-Refine [25] and CoVe [26]. Given the question, selected passages, and draft, the local LLM checks strictly for three factual defects: (1) mismatched figures, timelines, or Article/Clause citations; (2) claims unsupported by the context; and (3) rules borrowed from an unrelated topic. If a concrete defect is identified, the generator revises the draft once with the critique attached. Refusal drafts are deliberately excluded because development trials showed that critiquing refusals coerced the model into fabricating answers on out-of-scope queries. Finally, post-processing strips internal tags, normalizes LaTeX delimiters, and attaches structured source metadata (document title, Article, Clause, page).

### 4.5 Retrieval-Augmented Fine-Tuning (RAFT) with QLoRA

Adapting a local 7B model to university regulations admits two competing strategies: injecting institutional facts into weights via context-free QA fine-tuning, or teaching retrieval-grounding habits via context-conditioned RAFT [15]. In early exploratory testing on our v2 diagnostic set, two iterations of context-free SFT degraded RAG key-fact accuracy by −12.4 percentage points ($p = 0.003$) relative to the base model because the fine-tuned generator memorized templated answers and ignored retrieved passages.

We therefore trained Qwen2.5-7B-Instruct via QLoRA [14] on the 523-sample RAFT corpus (Section 3.3), formatted through the exact L7 prompt builder (including topic instructions and 4,096-token budget). Base weights $W \in \mathbb{R}^{d \times k}$ remained frozen in 4-bit NF4 precision while trainable low-rank adapters [28] updated hidden activations as

$$h = Wx + \frac{\alpha}{r} BAx, \tag{4}$$

with $B \in \mathbb{R}^{d \times r}$, $A \in \mathbb{R}^{r \times k}$, rank $r = 16$, scaling $\alpha = 32$, dropout 0, attached to all seven linear projections per Transformer block (`q, k, v, o, gate, up, down`). Optimization ran for 3 epochs on a single NVIDIA A100 GPU via Unsloth (learning rate 1e-4 with cosine schedule and 5% warmup, weight decay 0.01, effective batch size 8 via micro-batch 2 and 4 gradient accumulation steps, maximum sequence length 4,096). On the 60-query development set, the 15%-refusal-capped RAFT checkpoint outperformed base Qwen2.5-7B under blind judging (29 wins, 24 ties, 7 losses; sign test $p \approx 0.0003$) and was selected prior to unlocking the test set. Merged weights were quantized to GGUF (Q4_K_M) for identical local Ollama inference.

---

## 5. Experimental Setup and Evaluation Protocol

### 5.1 Hardware, Configurations, and Reproducibility Controls

All final test results originate from a single locked experimental execution on November 11, 2026 (`commit 17b5db7`) on an NVIDIA A100-SXM4 40 GB GPU (89.6 GB system RAM) serving 4-bit Q4_K_M models via Ollama at temperature = 0.3, with a generation prompt cap of 4,096 tokens and 512 maximum output tokens. Because Ollama's context window was not explicitly overridden in `commit 17b5db7`, Ollama defaulted to its 32,768-token tier on 40 GB GPUs, accommodating the longest CRAG grading prompts (~4,900 tokens).

To answer RQ1, we executed eight cumulative configurations (L0–L7) on Qwen2.5-7B-Instruct. To answer RQ2, we repeated L0, L5, and L7 with Qwen2.5-3B and Llama-3.1-8B-Instruct [13]. To answer RQ3, we evaluated the RAFT fine-tuned adapter at L0-ft, L5-ft, and L7-ft. Table 4 summarizes the ablation ladder and QLoRA hyperparameters.

**Table 4.** Cumulative ablation configurations (L0–L7, RQ1–RQ3) and QLoRA RAFT training hyperparameters.

| Configuration | Active Pipeline Components | QLoRA RAFT Hyperparameter | Value |
|---|---|---|---|
| L0 / L0-ft | Local 4-bit LLM only (no retrieval) | Base model | Qwen2.5-7B-Instruct (4-bit NF4) |
| L1 | L0 + dense retrieval (vietnamese-bi-encoder) | LoRA rank $r$ / scaling $\alpha$ / dropout | 16 / 32 / 0 |
| L2 | L1 + hybrid sparse–dense fusion (BM25Okapi + RRF) | Target linear projections | `q, k, v, o, gate, up, down` |
| L3 | L2 + cross-encoder reranking (bge-reranker-v2-m3) + topic filter | Learning rate / schedule | 1e-4, cosine decay, 5% warmup |
| L4 | L3 + deterministic rule engine (8 task types) | Weight decay / epochs | 0.01 / 3 epochs |
| L5 / L5-ft | L4 + post-generation rule-based output guard | Effective batch size | 8 (micro-batch 2 $\times$ 4 grad. accum.) |
| L6 | L5 + prompted CRAG grader, query rewrite, topic prompts | Max sequence length | 4,096 tokens |
| L7 / L7-ft | L6 + single-pass self-verification (full proposed system) | Train / validation samples | 467 / 56 (refusal targets $\le 15\%$) |

### 5.2 Evaluation Metrics, Blind Judging, Human Validation, and Statistical Tests

We deliberately avoid lexical overlap metrics such as BLEU [34] and ROUGE [35], because regulatory answers can paraphrase policy accurately with low n-gram overlap or mirror wording while inverting a single decisive number. Instead, we combine seven deterministic programmatic metrics (requiring no LLM) with blind semantic judging and human verification (Table 5).

**Table 5.** Deterministic and semantic evaluation metrics applied to the locked 115-query held-out benchmark.

| Metric | Operational Definition | Applicable Subset |
|---|---|---|
| Key-fact accuracy | Fraction of reference numerical values present in the answer (final numeric verdict for calculation queries) | 79 numeric queries (44 lookup + 35 numeric-output calc.; 7 categorical-output calc. excluded) |
| Citation accuracy | Recall of ground-truth regulatory Article identifiers cited in the answer | 107 queries with gold Articles |
| Hallucinated citation rate | Fraction of answers citing an Article absent from both gold references and retrieved passages | 115 queries |
| Gold-passage recall | Presence of at least one gold passage among the chunks provided to the generator | 115 queries |
| Refusal accuracy | Fraction of out-of-scope queries correctly refused | 6 out-of-scope queries (descriptive only) |
| False refusal rate | Fraction of answerable queries (whose reference does not state "not specified") wrongly refused | 99 strictly answerable queries |
| End-to-end latency | Median (p50) and 90th-percentile (p90) wall-clock latency in seconds | 115 queries |
| Blind LLM-as-a-Judge | 1–5 ordinal *Correctness*, *Faithfulness*, *Completeness*, binary *Fabricated Content* (0/1), and pointwise *Appropriate Refusal* | 460 runs (115 $\times$ 4 L7 systems) |

Because key-fact accuracy verifies numeric presence rather than semantic correctness, all 460 outputs at full pipeline L7 (Qwen2.5-7B, L7-ft, Qwen2.5-3B, and Llama-3.1-8B) were evaluated via blind LLM-as-a-Judge [36] using Claude Opus 5.5. To guard against position and identity biases [36], outputs were anonymized under random identifiers, shuffled in order, and scored independently (pointwise) alongside the question, reference answer, and source regulatory passages.

We validated judge reliability through three checks using Cohen's kappa [37] and quadratic weighted kappa [38],

$$\kappa = \frac{p_o - p_e}{1 - p_e}, \tag{5}$$

where $p_o$ and $p_e$ denote observed and chance-expected agreement. First, re-scoring 20 randomly selected items under fresh blind codes established strong intra-judge repeatability ($\kappa_w = 0.96$ correctness, 0.92 faithfulness, 0.94 completeness; exact match 80% / 65% / 70%). Second, on 50 diagnostic items from exploratory v2, human–judge agreement reached $\kappa_w = 0.96 / 0.86 / 0.97$. Third, directly on the locked test_v3 outputs, two authors independently blind-scored a stratified sample of 40 outputs (20 from L7 and 20 from L7-ft, anonymized and shuffled, without prior score calibration or cross-discussion); full inter-annotator and human–judge metrics are reported in Section 6.4.

Because every configuration answered the exact same 115 questions, all comparisons are strictly paired. We computed 95% confidence intervals via 5,000-resample query-level bootstrap [39], two-sided paired bootstrap $p$-values for deterministic metrics, and exact binomial sign tests on wins versus losses for ordinal judge scores. To control family-wise Type I error across multiple comparisons, we apply the Holm–Bonferroni sequentially rejective procedure [40] at $\alpha = 0.05$ across the 21 adjacent ablation comparisons (Table 7) and separately across the 3 paired judge comparisons against L7.

---

## 6. Results and Analysis

### 6.1 RQ1: Cumulative Ablation Study (Qwen2.5-7B-Instruct)

Table 6 and Figure 3 present the cumulative L0–L7 progression on the locked 115-query held-out benchmark, and Table 7 reports exact paired step differences with Holm–Bonferroni adjustment across all 21 adjacent tests.

**Table 6.** Cumulative ablation study (L0–L7) on Qwen2.5-7B-Instruct over the locked 115-query held-out test set. Values are percentages (%) except latency (s).

| Config | Added Component | Key-Fact Acc (%) | Citation Acc (%) | Halluc. Cit. (%) | Gold Recall (%) | False Refusal (%) | Latency p50 / p90 (s) |
|---|---|---|---|---|---|---|---|
| L0 | Base LLM only | 34.9 | 0.0 | 0.0 | 0.0 | 5.1 | 1.8 / 3.6 |
| L1 | + Dense retrieval | 49.5 | 37.6 | 7.8 | 49.6 | 22.2 | 2.7 / 4.2 |
| L2 | + Hybrid retrieval (BM25 + RRF) | 46.7 | 51.4 | 4.3 | 64.3 | 21.2 | 2.7 / 4.3 |
| L3 | + Cross-encoder reranking | 45.3 | 59.6 | 7.0 | 74.8 | 14.1 | 3.1 / 4.7 |
| L4 | + Deterministic rule engine | 60.8 | 61.9 | 10.4 | 73.9 | 15.2 | 3.4 / 4.5 |
| L5 | + Rule-based output guard | 61.6 | 63.5 | 10.4 | 73.9 | 16.2 | 3.2 / 4.8 |
| L6 | + CRAG grader, rewrite, topic prompts | 61.8 | 67.2 | 12.2 | 80.9 | 8.1 | 4.5 / 6.4 |
| L7 | + Self-verification (proposed) | 60.8 | 66.7 | 12.2 | 80.0 | 9.1 | 5.1 / 8.8 |

![Figure 3](fig3_ablation.png)
*Figure 3.* Progression of gold-passage recall, article citation accuracy, and key-fact accuracy across cumulative ablation stages L0–L7 on Qwen2.5-7B-Instruct ($N = 115$), with 95% query-level bootstrap confidence intervals (5,000 resamples).

**Table 7.** Paired adjacent step differences ($\Delta$ in percentage points [pp], 95% bootstrap CI, two-sided paired bootstrap $p$). Bold entries survive Holm–Bonferroni correction across all 21 comparisons at $\alpha = 0.05$.

| Ablation Step | Key-Fact Acc ($n = 79$) | Gold-Passage Recall ($n = 115$) | Citation Accuracy ($n = 107$) |
|---|---|---|---|
| L0 $\rightarrow$ L1 (+Dense) | $+14.7$ [$+4.8$; $+24.5$], $p = 0.006$ | **$+49.6$ [$+40.0$; $+58.3$], $p < 0.001$** | **$+37.6$ [$+29.3$; $+46.1$], $p < 0.001$** |
| L1 $\rightarrow$ L2 (+Hybrid) | $-2.9$ [$-12.3$; $+6.2$], $p = 0.555$ | **$+14.8$ [$+6.1$; $+23.5$], $p = 0.001$** | **$+13.9$ [$+4.9$; $+23.1$], $p = 0.002$** |
| L2 $\rightarrow$ L3 (+Rerank) | $-1.4$ [$-11.4$; $+8.8$], $p = 0.759$ | $+10.4$ [$+2.6$; $+18.3$], $p = 0.014$ | $+8.2$ [$+1.9$; $+14.8$], $p = 0.016$ |
| L3 $\rightarrow$ L4 (+Rules) | **$+15.5$ [$+5.6$; $+25.9$], $p = 0.002$** | $-0.9$ [$-2.6$; $0.0$], $p = 0.728$ | $+2.3$ [$-3.3$; $+8.3$], $p = 0.436$ |
| L4 $\rightarrow$ L5 (+Guard) | $+0.8$ [$-5.6$; $+7.3$], $p = 0.810$ | $0.0$ [$0.0$; $0.0$], $p = 1.000$ | $+1.6$ [$-2.8$; $+6.1$], $p = 0.512$ |
| L5 $\rightarrow$ L6 (+CRAG) | $+0.1$ [$-4.8$; $+5.1$], $p = 0.943$ | $+7.0$ [$0.0$; $+13.9$], $p = 0.056$ | $+3.7$ [$-1.5$; $+9.3$], $p = 0.167$ |
| L6 $\rightarrow$ L7 (+Self-Verif) | $-1.0$ [$-4.9$; $+3.0$], $p = 0.628$ | $-0.9$ [$-2.6$; $0.0$], $p = 0.747$ | $-0.5$ [$-5.1$; $+4.0$], $p = 0.837$ |

Five empirical conclusions emerge from RQ1:

1. Multi-stage retrieval drives grounding, but retrieval alone does not solve numeric reasoning. Without retrieval (L0), citation accuracy is 0.0%. Adding dense retrieval (L1), BM25–RRF hybrid fusion (L2), and cross-encoder reranking (L3) lifts gold-passage recall monotonically from 0.0% $\rightarrow$ 49.6% $\rightarrow$ 64.3% $\rightarrow$ 74.8% and citation accuracy from 0.0% $\rightarrow$ 37.6% $\rightarrow$ 51.4% $\rightarrow$ 59.6%. Four retrieval gains survive Holm correction (L0 $\rightarrow$ L1 recall/citation, $p_{\text{adj}} < 0.001$; L1 $\rightarrow$ L2 recall $p_{\text{adj}} = 0.015$, citation $p_{\text{adj}} = 0.029$), while L2 $\rightarrow$ L3 shows strong unadjusted improvements ($p = 0.014$ and $0.016$; $p_{\text{adj}} = 0.210$ and $0.230$ under 21-test correction). Yet key-fact accuracy stagnates across L1–L3 (49.5%, 46.7%, 45.3%), demonstrating that locating the correct statutory article does not prevent arithmetic errors by a 7B generator.
2. The deterministic rule engine delivers the largest single accuracy leap. Moving from L3 to L4 raises key-fact accuracy by +15.5 pp ($p = 0.002$, Holm $p_{\text{adj}} = 0.034$). Disaggregating by question type clarifies the mechanism: among the 42 calculation queries, 7 have purely categorical outputs (4 letter-grade conversions, 2 conduct-tier classifications, and 1 non-applicable downgrade check) and are excluded from numeric key-fact scoring; on the remaining 35 numeric-output calculation queries, key-fact accuracy surges from 54.3% (19/35) to 88.6% (31/35), whereas numeric lookup accuracy ($n = 44$) remains virtually unchanged (38.2% vs. 38.7%).
3. The rule-based output guard acts as a low-overhead safety net. Stage L4 $\rightarrow$ L5 shifts aggregate metrics by less than 1.6 pp ($p > 0.50$) because Qwen2.5-7B rarely contradicts explicitly prepended rule outputs; nevertheless, the guard adds negligible latency (< 1 ms) and deterministically prevents silent overrides on edge cases.
4. Prompted CRAG grading improves recall via re-selection rather than three-tier branching. Adding L6 lifts gold-passage recall by +7.0 pp (73.9% $\rightarrow$ 80.9%, $p = 0.056$) and halves false refusals (16.2% $\rightarrow$ 8.1%) at a median latency cost of +1.3 s (3.2 s $\rightarrow$ 4.5 s). Inspecting internal grader decisions reveals why: Qwen2.5-7B classifies 103/115 queries (89.6%) as *Uncertain*, 9 as *Sufficient*, only 2 as *Insufficient*, and 1 as malformed JSON, triggering query rewriting on just 5.2% of queries (31.3% precision among kept passages). Thus, the measured recall gain stems primarily from inspecting 15 reranked candidates and promoting lower-ranked relevant chunks rather than from three-tier rewrite branching.
5. Same-context self-verification yields a null result at high tail-latency cost. Stage L6 $\rightarrow$ L7 changes every deterministic metric by at most ±1.0 pp ($p \ge 0.628$) while inflating p90 latency from 6.4 s to 8.8 s (+37.5%). We diagnose the underlying echo-chamber failure in Section 6.5.

### 6.2 RQ2: Generalization Across Open-Weight Backbones

Table 8 compares Qwen2.5-7B-Instruct against Qwen2.5-3B and Llama-3.1-8B-Instruct at L0, L5, and L7, alongside L7 blind judge scores and structured-output compliance diagnostics.

**Table 8.** Cross-backbone comparison at L0, L5, and L7 ($N = 115$), including L7 blind LLM-as-a-Judge scores (1–5 scale) and CRAG / self-verification diagnostics.

| Model | Config | Key-Fact (%) | Citation (%) | Gold Recall (%) | False Ref. (%) | p50 (s) | Judge Corr / Faith / Comp (L7) | Fab. (%) (L7) | CRAG JSON Fail (L7) | Self-Verif Regen (L7) |
|---|---|---|---|---|---|---|---|---|---|---|
| Qwen2.5-7B | L0 / L5 / L7 | 34.9 / 61.6 / 60.8 | 0.0 / 63.5 / 66.7 | 0.0 / 73.9 / 80.0 | 5.1 / 16.2 / 9.1 | 1.8 / 3.2 / 5.1 | **3.25 / 3.30 / 2.99** | 43.5 | 2/115 | 35.7% |
| Qwen2.5-3B | L0 / L5 / L7 | 9.5 / 63.9 / 57.9 | 0.0 / 56.6 / 65.4 | 0.0 / 73.9 / 74.8 | 16.2 / 11.1 / 12.1 | 0.9 / 2.7 / 4.4 | 2.90 / 2.92 / 2.76 | 52.2 | **110/115** | 69.1% |
| Llama-3.1-8B | L0 / L5 / L7 | 14.1 / 60.3 / 58.0 | 0.0 / 63.4 / 68.2 | 0.0 / 73.9 / 80.9 | 13.1 / 4.0 / 13.1 | 1.4 / 2.8 / 5.2 | 2.98 / 3.28 / 2.76 | **38.3** | 4/115 | 62.5% |

Two sharply contrasting patterns answer RQ2. First, the architectural gains from hybrid retrieval, cross-encoder reranking, and deterministic rule reasoning (L0 $\rightarrow$ L5) generalize robustly across all three backbones: key-fact accuracy leaps from 34.9% to 61.6% (Qwen2.5-7B), 9.5% to 63.9% (Qwen2.5-3B), and 14.1% to 60.3% (Llama-3.1-8B), converging to nearly identical automatic scores at L5 (60.3%–63.9% key-fact; 73.9% gold recall). Second, LLM-driven pipeline stages (L5 $\rightarrow$ L7) are highly backbone-dependent. Qwen2.5-3B produces malformed JSON in the CRAG grader on 110/115 queries (95.7%), effectively disabling passage re-selection (gold recall flat at 74.8%), while triggering noisy self-verification regeneration on 69.1% of eligible queries and dropping key-fact accuracy by 6.0 pp (63.9% $\rightarrow$ 57.9%). Llama-3.1-8B complies with JSON formatting (4/115 failures) and matches Qwen2.5-7B in recall (80.9%), but over-classifies 59/115 queries as *Sufficient* (vs. 9/115 for Qwen2.5-7B) and triggers self-verification regeneration on 62.5% of queries.

Under blind LLM-as-a-Judge evaluation at L7, Qwen2.5-7B (3.25 correctness; 45.2% scoring $\ge 4$) significantly outperforms Qwen2.5-3B (2.90; 36.5% $\ge 4$; 16 wins, 58 ties, 41 losses; mean difference −0.36 [−0.55; −0.17], sign test $p = 0.0013$, Holm $p_{\text{adj}} = 0.004$) and exceeds Llama-3.1-8B (2.98; 40.0% $\ge 4$; 20 wins, 61 ties, 34 losses; mean difference −0.27 [−0.49; −0.05], sign test $p = 0.0759$, though Llama-3.1-8B exhibits a slightly lower fabrication rate of 38.3% vs. 43.5%). Consequently, Qwen2.5-7B offers the strongest foundation for downstream RAFT adaptation.

### 6.3 RQ3: Impact and Trade-Offs of RAFT Fine-Tuning

Table 9 and Figure 4 summarize the deterministic and blind-judge impact of replacing base Qwen2.5-7B with the QLoRA RAFT adapter (-ft) across L0, L5, and L7.

**Table 9.** Comparison of base Qwen2.5-7B and QLoRA RAFT (-ft): (a) deterministic metrics at L0, L5, L7 and (b) blind LLM-as-a-Judge breakdown at L7 across all 115 queries, 75 real student questions, and 40 calculation queries.

| Panel (a) Deterministic Metrics | Key-Fact (%) | Citation (%) | Halluc. Cit. (%) | Gold Recall (%) | False Refusal (%) | Latency p50 (s) |
|---|---|---|---|---|---|---|
| L0 (Base LLM only) | 34.9 | 0.0 | 0.0 | 0.0 | 5.1 | 1.8 |
| L0-ft (RAFT LLM only) | 12.9 | 0.0 | 0.0 | 0.0 | 12.1 | 1.0 |
| L5 (Base + Hybrid/Rerank/Rules/Guard) | 61.6 | 63.5 | 10.4 | 73.9 | 16.2 | 3.2 |
| L5-ft (RAFT + Hybrid/Rerank/Rules/Guard) | 59.8 | 58.2 | 4.3 | 73.9 | 22.2 | 2.5 |
| L7 (Base full pipeline) | 60.8 | 66.7 | 12.2 | 80.0 | 9.1 | 5.1 |
| L7-ft (RAFT full pipeline) | **64.7** | 63.6 | **4.3** | 80.0 | 22.2 | 4.3 |

| Panel (b) Blind Judge (L7 vs. L7-ft) | Correctness (1–5) | Faithfulness (1–5) | Completeness (1–5) | Fabricated (%) | Score $\ge 4$ (%) | Appropriate Refusal |
|---|---|---|---|---|---|---|
| All 115 queries — L7 (Base) | 3.25 | 3.30 | 2.99 | 43.5 | 45.2 | 2/5 |
| All 115 queries — L7-ft (RAFT) | **3.51** | **3.88** | **3.20** | **25.2** | **51.3** | **5/6** |
| Real student queries (75) — L7 (Base) | 2.44 | 2.63 | 2.08 | 61.3 | 17.3 | 2/5 |
| Real student queries (75) — L7-ft (RAFT) | **2.83** | **3.53** | **2.36** | **32.0** | **25.3** | **5/6** |
| Calculation queries (40) — L7 (Base) | 4.78 | 4.58 | 4.70 | 10.0 | 97.5 | 0/0 |
| Calculation queries (40) — L7-ft (RAFT) | **4.80** | 4.53 | **4.78** | 12.5 | **100.0** | 0/0 |

*Note on Table 9(b):* Appropriate Refusal counts only anonymized outputs for which the pointwise blind judge independently judged refusal to be warranted (`should_refuse_ok` non-null), causing the denominator to vary slightly across runs (5 for L7 vs. 6 for L7-ft across the 6 ground-truth out-of-scope queries; deterministic refusal accuracy over all 6 fixed out-of-scope queries is 3/6 = 50.0% for both L7 and L7-ft).

![Figure 4](fig4_judge_raft.png)
*Figure 4.* Blind LLM-as-a-Judge evaluation and RAFT faithfulness–refusal trade-offs on the locked 115-query benchmark. (a) Mean correctness, faithfulness, and completeness scores (with 95% bootstrap CIs) for all four L7 systems. (b) Direct comparison of base L7 versus L7-ft across blind-judge fabricated content, deterministic hallucinated citations, and false refusals.

Four findings define RQ3:

1. Significant gains in correctness and faithfulness concentrated on real student queries. Across all 115 queries, L7-ft outperforms L7 on correctness in 36 queries, ties in 62, and loses in 17 (mean gain +0.26 [+0.08; +0.44], sign test $p = 0.0127$, Holm-adjusted across the three judge comparisons $p_{\text{adj}} = 0.025$). Automated hallucinated citations drop by 7.8 pp (12.2% $\rightarrow$ 4.3%, paired bootstrap $p = 0.025$), and blind-judge ordinal faithfulness rises from 3.30 to 3.88 overall (2.63 to 3.53 on the 75 real student questions). The blind judge also flags fewer fabricated responses (43.5% $\rightarrow$ 25.2% overall; 61.3% $\rightarrow$ 32.0% on real questions), though we note in Section 6.4 that this binary flag exhibits substantially lower human–judge agreement than ordinal ratings. Because the rule engine already drives calculation accuracy near ceiling (4.78 vs. 4.80; 97.5% vs. 100.0% $\ge 4$), virtually all RAFT gains occur on the 75 real student questions.
2. Consistency with context reliance rather than parametric memorization (with refusal confound). When stripped of retrieval (L0-ft), key-fact accuracy falls to 12.9% versus 34.9% for base L0. While inconsistent with simple memorization of institutional figures into weights, this aggregate drop cannot be attributed solely to non-memorization because L0-ft also refuses more frequently overall (12.1% vs. 5.1%). Disaggregating by question type clarifies both effects: on numeric calculation queries ($n = 35$), higher refusal (16.7% vs. 4.8%) explains part of the decline (54.3% $\rightarrow$ 27.1%), whereas on numeric lookup queries ($n = 44$), false refusal is identical (7.7% in both) yet key-fact accuracy still falls from 19.5% to 1.6%, indicating that L0-ft produces shorter, figure-free cautious responses rather than recalling memorized numbers when context is withheld.
3. Apparent sensitivity to prompt-format alignment (exploratory observation). At L5-ft, where L6 topic prompts and CRAG passage selection are absent, automatic metrics do not exceed base L5 (−1.8 pp key-fact, $p = 0.607$; −5.3 pp citation, $p = 0.119$). At L7-ft, deterministic key-fact accuracy shifts positively (+4.0 pp [−2.7; +10.8]), alongside faster median latency (4.3 s vs. 5.1 s due to more concise outputs); however, this automatic difference is not statistically significant ($p = 0.240$), and blind LLM judging was conducted only at L7 rather than L5-ft. While compatible with prompt-format alignment between RAFT training and L7 inference, verifying an actual interaction effect requires blind judging at L5-ft and a larger test sample.
4. Explicit faithfulness–refusal trade-off. Improved restraint comes at a clear cost: false refusals more than double from 9.1% (L7) to 22.2% (L7-ft), concentrated heavily in procedural queries (18.8% $\rightarrow$ 62.5%) and lookup queries (15.4% $\rightarrow$ 25.6%).

### 6.4 Dual-Annotator Blind Human Validation

To guard against shared-family bias from using Claude Opus in reference drafting, RAFT distillation, and blind judging, two authors independently blind-scored a stratified sample of 40 test outputs (20 from L7 and 20 from L7-ft) without prior calibration. Table 10 summarizes inter-annotator and human–judge agreement.

**Table 10.** Blind human validation on 40 stratified test_v3 outputs (20 L7 + 20 L7-ft): quadratic weighted $\kappa$ (1–5 scales), unweighted binary fabrication $\kappa$, $\pm 1$ correctness agreement, and Spearman rank correlation $\rho$.

| Comparison Pair | $n$ | $\kappa_w$ Correct. | $\kappa_w$ Faithful. | $\kappa_w$ Complete. | $\kappa$ Fabric. | Within $\pm 1$ Correct. | Spearman $\rho$ (Corr / Faith / Comp) |
|---|---|---|---|---|---|---|---|
| Rater 1 vs. Rater 2 (Inter-annotator) | 40 | 0.52 | 0.50 | 0.44 | 0.34 | 72.5% | 0.60 / 0.56 / 0.58 |
| Rater 1 vs. LLM-as-a-Judge | 40 | 0.37 | 0.26 | 0.29 | 0.17 | 65.0% | 0.54 / 0.39 / 0.53 |
| Rater 2 vs. LLM-as-a-Judge | 40 | 0.76 | 0.64 | 0.56 | 0.33 | 85.0% | 0.80 / 0.69 / 0.70 |
| Human Mean vs. LLM-as-a-Judge | 40 | 0.60 | 0.48 | 0.45 | 0.39 | 75.0% | **0.79 / 0.67 / 0.72** |

Between the two human raters, agreement on ordinal scales is moderate ($\kappa_w = 0.52 / 0.50 / 0.44$; 72.5% within $\pm 1$ point on correctness), reflecting an uncalibrated leniency offset: Rater 1 awarded systematically higher correctness scores (mean 4.33) than Rater 2 (3.60) and the LLM judge (3.20). Because quadratic $\kappa$ penalizes systematic level shifts, rank correlation provides a cleaner indicator of relative ordering: the mean of the two human raters correlates strongly with the blind LLM judge (Spearman $\rho = 0.79$ for correctness, 0.67 faithfulness, 0.72 completeness; Rater 2 alone reaches $\kappa_w = 0.76$ and $\rho = 0.80$ with 85.0% $\pm 1$ agreement). Crucially, on the exact same 40 blind items, both human raters independently ranked L7-ft above L7 on correctness (4.35 vs. 4.30 for Rater 1; 3.65 vs. 3.55 for Rater 2) and faithfulness (4.65 vs. 4.40; 3.90 vs. 3.80), while noting slightly lower completeness (4.25 vs. 4.40; 3.55 vs. 3.80)—corroborating the ordinal direction of RQ3 independently of the LLM judge. In contrast, the binary fabrication label showed only fair agreement ($\kappa = 0.17$–$0.39$; raw binary agreement 67.5%–75.0%), and on this 40-item subset the human raters' binary flags (4/20 [20%] and 5/20 [25%] for L7 vs. 5/20 [25%] and 6/20 [30%] for L7-ft) did not mirror the judge's binary reduction (7/20 [35%] to 5/20 [25%]). This divergence indicates that binary fabrication judgments are sensitive to subjective boundary definitions of minor unstated elaboration, so conclusions regarding improved grounding should rest primarily on the human-corroborated ordinal faithfulness gains and the deterministic reduction in hallucinated citations rather than on the binary fabrication flag alone.

### 6.5 Diagnostic Error Analysis and Qualitative Case Studies

To identify remaining bottlenecks, we dissected failure modes across all 115 test queries.

Generation, not retrieval, is the primary bottleneck on real student queries. Table 11 breaks down blind correctness on the 65 lookup and procedural queries by whether retrieval captured at least one gold passage. Base L7 retrieved a gold passage on 54/65 queries (83.1%), yet only 12 of those 54 achieved a correctness score $\ge 4$ (mean 2.63), with the judge flagging fabricated content on 33/54 (61.1%). With virtually identical retrieval (55/65 hits), L7-ft improved mean correctness to 2.91 (14 $\ge 4$) and halved fabrication among hit queries to 17/55 (30.9%). When retrieval missed (11 queries for L7), zero answers scored $\ge 4$. Across all 115 queries, the 23 retrieval misses in L7 decomposed into 10 wrong-document failures (typically colloquial phrasing diverging from regulatory vocabulary), 9 right-document/wrong-article misses, and 4 right-article/wrong-clause misses.

**Table 11.** Retrieval-hit versus generation-error breakdown on 65 lookup and procedural queries (blind judge correctness, 1–5 scale).

| System | Gold Passage | Queries | Mean Correctness | Score Distribution (1 / 2 / 3 / 4 / 5) | Score $\ge 4$ | Fabricated |
|---|---|---|---|---|---|---|
| L7 (Base) | Hit | 54 | 2.63 | 9 / 20 / 13 / 6 / 6 | 12 | 33/54 |
| L7 (Base) | Miss | 11 | 1.91 | 4 / 4 / 3 / 0 / 0 | 0 | — |
| L7-ft (RAFT) | Hit | 55 | 2.91 | 5 / 13 / 23 / 10 / 4 | 14 | 17/55 |
| L7-ft (RAFT) | Miss | 10 | 2.20 | 3 / 3 / 3 / 1 / 0 | 1 | — |

Anatomy of RAFT false refusals and structural trade-offs. Counting every answer triggering the refusal detector across all 109 answerable queries (a broader denominator than Table 9's 99 strictly answerable queries), L7-ft produced 25/109 refusal-flagged responses (12 procedural, 11 lookup, 1 calculation, 1 ambiguous) compared with 11/109 for L7. Notably, 17 of L7-ft's 25 flagged outputs had retrieved the gold passage, and many were *partial answers* supplemented with a disclaimer noting unaddressed details (mean correctness 2.48; 14/25 scored $\ge 3$). Furthermore, whereas CRAG grading reduced false refusals for base Qwen2.5-7B (19 at L5 $\rightarrow$ 11 at L7), it had no effect on the fine-tuned model (24 at L5-ft $\rightarrow$ 25 at L7-ft), suggesting that the 14.9% refusal-target proportion in RAFT training calibrated the generator toward abstention whenever real questions add situational specifics not explicitly enumerated in a regulation.

Additional programmatic diagnostics. Self-verification triggered regeneration on 20/56 verified queries in L7 and 13/44 in L7-ft; because the verifier audits the draft against the *exact same* retrieved passages, retrieval misses and corrupted tables produce an echo chamber where regeneration cannot recover missing facts. On 65 lookup/procedural queries, L7-ft omitted explicit Article numbers more often (18/65 vs. 3/65 for L7), trading higher citation precision (fewer hallucinated citations) for lower citation recall. Conversely, L7-ft eliminated internal system-tag leakage (0/115 vs. 3/115 in L7), and zero outputs in any configuration leaked Chinese characters or raw None literals. The rule engine misfired on 7/73 non-calculation queries, and the rule guard cleanly retained the LLM draft (`keep`) in all 7 cases without degrading accuracy.

Table 12 illustrates four representative held-out test queries contrasting L0, L7, and L7-ft directly.

**Table 12.** Qualitative diagnostic comparison across L0, L7, and L7-ft on four representative held-out test queries.

| Query ID & Topic | L0 (LLM Only) | L7 (Full · Base Qwen2.5-7B) | L7-ft (Full · RAFT Qwen2.5-TDTU) | Diagnostic Insight |
|---|---|---|---|---|
| `t3_R422` (Lookup: *Cumulative GPA calculation*) | Invents a generic formula referencing a *"5-point scale"*; no citation | Retrieves Cl. 3–4 Art. 27 correctly but **inverts** the text, claiming waived/preserved courses are *excluded* (Corr 3, Faith 2, Fab: Yes) | Accurately states preserved & recognized courses are included, weighted by credits, rounded to 2 decimals; cites Cl. 3 Art. 27 (Corr 5, Faith 5, Fab: No) | RAFT eliminates context misreading on identical retrieved evidence |
| `t3_R823` (Lookup: *Aptis ESOL score for English exemption*) | Confuses with TOEIC thresholds (480/675/930) and invents *"147/150"* | Misreads threshold as *"153"* and wrongly declares student ineligible (Corr 2, Faith 2, Fab: Yes) | Correctly cites 2022-and-earlier scope and states the score table is absent from retrieved excerpts instead of guessing (Corr 3, Faith 4, Fab: No) | RAFT suppresses numerical fabrication under incomplete context |
| `t3_R885` (Procedural: *Deferring a summer swimming exam*) | Fabricates required documents including ID photocopies and *"official enrollment book"* | Retrieves Cl. 2 Art. 25 and adapts general exam-deferral (H grade) procedure at Academic Affairs (Corr 3, Faith 2, Fab: No) | Refuses outright (*"not found in regulations"*) because text does not mention *"summer swimming"* explicitly (Corr 1, Faith 4, Fab: No) | RAFT trade-off: over-refusal when general procedures must be applied to specific cases |
| `t3_R274` (Lookup: *Conduct deduction for missing opening ceremony*) | Speculates that informing the faculty avoids any penalty | Retrieval misses Art. 5 (*Conduct Regulation*) due to colloquial wording; misapplies Art. 25 (H grade) to conclude *"no deduction"* (Corr 1, Faith 1, Fab: Yes) | Same retrieval miss, but explicitly states retrieved passages do not govern opening-ceremony absence instead of guessing (Corr 1, Faith 2, Fab: No) | Retrieval-miss ceiling: L7 fabricates; L7-ft safely abstains |

---

## 7. Discussion, Limitations, and Future Work

### 7.1 Practical Deployment Implications

Although hybrid retrieval, deterministic rules, and RAFT fine-tuning yield statistically verified improvements, absolute performance on open-ended real student questions remains modest: the best configuration (L7-ft) averages 2.83/5 correctness on the 75 real forum questions, with 25.3% scoring $\ge 4$. Real student inquiries are lengthy, contextual, and frequently touch administrative nuances absent from statutory text. Consequently, at its current capability, a 7B local RAG system should not replace human academic advisors; rather, it is appropriately positioned as a citation-grounded lookup assistant that locates governing Articles and computes deterministic checks for students to verify directly against linked PDFs.

Our controlled ablation provides concrete architectural guidance for universities deploying local open-weight advising tools:

1. Retain high-ROI deterministic and retrieval layers: Hybrid BM25 + dense RRF retrieval and the externalized YAML rule engine + guard deliver Holm-significant gains across the benchmark, complemented by cross-encoder reranking (consistent unadjusted recall/citation improvements, though non-significant after 21-test Holm correction); together, L0 $\rightarrow$ L5 generalizes reliably across every 3B–8B backbone at modest latency (~3.2 s median at L5).
2. Gate CRAG grading by model scale and test omitting same-context self-verification: Prompted CRAG grading is viable only on models with reliable structured JSON adherence (>= 7B) and should be avoided on 3B models. Because same-context self-verification (L6 $\rightarrow$ L7) added +2.4 s to p90 latency on base Qwen2.5-7B without improving any metric, omitting self-verification on top of RAFT (an untested L6-ft configuration) represents a plausible deployment hypothesis to reduce latency without sacrificing faithfulness; however, because L6-ft was not executed in the locked test run, direct empirical evaluation is required before production adoption.
3. Preserve local execution and explicit attribution: We validated end-to-end deployability in a reference FastAPI + React web prototype streaming retrieval traces, rule-engine breakdowns, and deep-linked PDF citations locally via Ollama (~5 GB VRAM), demonstrating that privacy-preserving institutional deployment is feasible without commercial API exposure.

### 7.2 Methodological and Data Limitations

Several limitations bound the interpretation of our results and should be weighed explicitly:

1. Sample size and single-run variance: The locked test set contains 115 queries (75 real, 40 calculation; only 6 out-of-scope and 2 ambiguous), producing wide bootstrap confidence intervals (~±9 pp on automatic metrics) that cannot resolve small effect sizes. Moreover, each configuration was executed once at temperature = 0.3; run-to-run sampling variance remains unmeasured.
2. Corpus gaps and selective table remediation: Sixty low-confidence scanned pages were excluded—primarily 54/76 pages of the *Tuition Refund Policy*—leaving refund inquiries chronically under-supported. Three corrupted tables were remediated after discovery during reference auditing (a minor, explicitly documented interaction with the test set), while remaining tables were not systematically audited (live prototyping later exposed an unparsed scholarship table flattened into continuous text).
3. Shared model family and noisy binary fabrication labels: Claude Opus assisted in drafting initial reference answers, distilling RAFT targets, and executing blind LLM-as-a-Judge scoring, creating potential stylistic alignment bias. We mitigated—but cannot completely eliminate—this risk by anchoring conclusions simultaneously in judge-independent deterministic metrics, a 36/75 manual reference audit (94.4% pass rate, documenting 1–2/115 residual edge cases), and independent dual-human blind scoring on 40 test outputs corroborating L7-ft > L7 on ordinal correctness and faithfulness. However, binary fabrication agreement was only fair ($\kappa = 0.17$–$0.39$) and human raters did not reproduce the judge's binary drop on the 40-item subset, indicating that binary hallucination labels remain noisier than ordinal faithfulness and deterministic citation checks. Additionally, the 523 RAFT training answers were verified automatically for verbatim quotes rather than manually audited one by one, and the 40 calculation queries were verified by the research team rather than an independent external auditor.
4. Institutional scope and temporal regulatory drift: All documents and forum posts originate from a single university snapshot (October 2026). The pipeline currently lacks effective-date metadata to resolve amended or superseded decisions automatically.

### 7.3 Future Work

Five concrete engineering and research directions follow directly from our error analysis:

1. Calibrated partial-answer RAFT training: Reducing refusal targets further (e.g., 5%–10%) and introducing explicit training examples that apply general statutory procedures (such as Article 25 exam deferral) to concrete student scenarios while flagging institutional caveats should mitigate procedural over-refusal without forfeiting faithfulness.
2. Independent-evidence verification: Replacing same-context self-verification with true Chain-of-Verification [26]—where atomic claims trigger fresh sub-queries against the full index—addresses the echo-chamber limitation observed at L7.
3. Layout-aware table and scan ingestion: Applying vision-language document parsers or dedicated table-extraction pipelines to all 32 PDFs—especially the 54 excluded *Tuition Refund* pages—will close the primary corpus coverage gap.
4. Rule-engine expansion and cross-domain validation: Extending `configs/academic_rules.yaml` to cover multi-factor scholarship eligibility and foreign-language certificate equivalencies, removing unnecessary GPA prerequisites when no graduation downgrade condition triggers, and evaluating our hybrid retrieval + CRAG pipeline on external Vietnamese legal benchmarks such as ALQAC 2023 [33] will test cross-institution generalizability.
5. Multi-seed evaluation and authenticated campus pilot: Running multi-seed variance checks, adding effective-date versioning to chunk metadata, and piloting the application under student SSO authentication with pre-storage anonymization and rate limiting will enable longitudinal evaluation with real students.

---

## 8. Conclusion

This study presented a locally deployable neuro-symbolic Corrective RAG and RAFT framework for Vietnamese university regulatory question answering and evaluated every component through a locked, leakage-controlled ablation study on 115 queries (75 real student forum questions and 40 calculation tasks). Our empirical findings establish three practical principles for domain-specific institutional QA. First, dense retrieval, hybrid BM25–RRF fusion, and deterministic rule offloading account for the dominant, Holm-significant gains in citation grounding (0.0% $\rightarrow$ 67.2% by L6), gold-passage recall (0.0% $\rightarrow$ 80.9%), and numeric calculation accuracy (54.3% [19/35] $\rightarrow$ 88.6% [31/35]), complemented by positive unadjusted reranking trends, and the combined L0 $\rightarrow$ L5 pipeline generalizes reliably across 3B–8B open-weight backbones. Second, LLM-dependent control layers must be validated empirically rather than assumed beneficial: prompted CRAG grading collapses on Qwen2.5-3B (110/115 JSON failures), and same-context self-verification increases tail latency without improving accuracy. Third, QLoRA RAFT fine-tuning on real retrieved contexts with capped refusal targets (14.9%) significantly outperforms base prompting on blind correctness (3.51 vs. 3.25, $p_{\text{adj}} = 0.025$), raises ordinal faithfulness (3.30 $\rightarrow$ 3.88; directionally corroborated by dual blind human evaluation), and cuts deterministic hallucinated citations (12.2% $\rightarrow$ 4.3%, $p = 0.025$)—alongside lower judge-flagged fabrication (43.5% $\rightarrow$ 25.2%, subject to fair binary $\kappa$)—while exposing an explicit faithfulness–refusal trade-off (9.1% $\rightarrow$ 22.2% false refusals) that defines the next frontier for trustworthy local academic assistants.

---

## Data and Code Availability Statement

To enable full experimental reproducibility, all source code, dependencies (`requirements.txt`), the YAML rule store (`configs/academic_rules.yaml`), the 32 public TDTU regulatory PDFs, the 953 processed article-level chunks (`data/processed/chunks.json`), the 40 calculation benchmark queries (`data/eval/test_v2_calc.jsonl`), automated unit tests (245 `pytest` cases), training and evaluation notebooks, blind-judging scripts, and aggregate evaluation tables (`docs/evaluation/test_v3/`) are publicly available under the MIT License at `https://github.com/DongKhoiDev/tdtu-student-assistant`. The fine-tuned QLoRA RAFT adapter (Qwen2.5-7B-TDTU-RAFT) is publicly hosted on Hugging Face at `https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora` for use with the open base model `Qwen/Qwen2.5-7B-Instruct` and public retrieval models `bkai-foundation-models/vietnamese-bi-encoder` and `BAAI/bge-reranker-v2-m3`. Verbatim real student forum questions are withheld from public repositories to safeguard student privacy; the integrity of the locked 115-query held-out benchmark is cryptographically recorded via SHA-256 (`b8c67762feeb403e`).

---

## References

[1] A. Vaswani et al., “Attention is all you need,” in *Advances in Neural Information Processing Systems (NeurIPS)*, 2017.

[2] Z. Ji et al., “Survey of hallucination in natural language generation,” *ACM Computing Surveys*, vol. 55, no. 12, 2023.

[3] P. Lewis et al., “Retrieval-augmented generation for knowledge-intensive NLP tasks,” in *Advances in Neural Information Processing Systems (NeurIPS)*, 2020.

[4] Y. Gao et al., “Retrieval-augmented generation for large language models: A survey,” arXiv preprint arXiv:2312.10997, 2023.

[5] Thiem Nguyen Ba, Vinh Doan The, Tung Pham Quang, and Toan Tran Van, “Vietnamese legal information retrieval in question-answering system,” arXiv preprint arXiv:2409.13699, 2024.

[6] Pham Thi Xuan Hien, Duong Ngoc Thao Nhi, and Pham Thi Ngoc Huyen, “Integrating information retrieval and large language models for Vietnamese legal document query systems,” in *Proc. IC3K 2025, Vol. 2: KMIS*, SciTePress, 2025, pp. 290–300, doi: 10.5220/0013751200004000.

[7] Thanh Ma, Tri-Tam La, Lam-Thu Le Huu, Minh-Nghi Nguyen, and Khanh-Van Pham Luu, “REBot: From RAG to CatRAG with semantic enrichment and graph routing,” arXiv preprint arXiv:2510.01800, 2025.

[8] Long Nguyen and Tho Quan, “URAG: Implementing a unified hybrid RAG for precise answers in university admission chatbots – A case study at HCMUT,” arXiv preprint arXiv:2501.16276, 2025.

[9] A. Nguyen-Duc et al., “An empirical study of multi-agent RAG for real-world university admissions counseling,” arXiv preprint arXiv:2507.11272, 2025.

[10] Nguyen Trong Hien, Phung Quang Vinh, Le Thien Khiem, Dang Bao Dang, and Nguyen Minh Tuan, “ChatCVHT: An academic advising chatbot based on semantic retrieval, with topic routing and confidence threshold calibration,” *Tạp chí Y Dược học Phạm Ngọc Thạch*, vol. 5, no. 2, pp. 112–125, 2026, doi: 10.59715/pntjmp.5.2.12.

[11] Do Minh Duc, Nguyen Van Vinh, and Dam Cong Thang, “Using large language models for education managements in Vietnamese with low resources,” arXiv preprint arXiv:2501.15022, 2025.

[12] Qwen Team, “Qwen2.5 technical report,” arXiv preprint arXiv:2412.15115, 2024.

[13] A. Grattafiori et al., “The Llama 3 herd of models,” arXiv preprint arXiv:2407.21783, 2024.

[14] T. Dettmers, A. Pagnoni, A. Holtzman, and L. Zettlemoyer, “QLoRA: Efficient finetuning of quantized LLMs,” in *Advances in Neural Information Processing Systems (NeurIPS)*, 2023.

[15] T. Zhang et al., “RAFT: Adapting language model to domain specific RAG,” in *Proc. First Conference on Language Modeling (COLM)*, 2024.

[16] V. Karpukhin et al., “Dense passage retrieval for open-domain question answering,” in *Proc. EMNLP*, 2020.

[17] S. Robertson and H. Zaragoza, “The probabilistic relevance framework: BM25 and beyond,” *Foundations and Trends in Information Retrieval*, vol. 3, no. 4, 2009.

[18] G. V. Cormack, C. L. A. Clarke, and S. Büttcher, “Reciprocal rank fusion outperforms Condorcet and individual rank learning methods,” in *Proc. SIGIR*, 2009.

[19] R. Nogueira and K. Cho, “Passage re-ranking with BERT,” arXiv preprint arXiv:1901.04085, 2019.

[20] BAAI, “bge-reranker-v2-m3,” Hugging Face model card, 2024. [Online]. Available: https://huggingface.co/BAAI/bge-reranker-v2-m3

[21] J. Chen, S. Xiao, P. Zhang, K. Luo, D. Lian, and Z. Liu, “BGE M3-Embedding: Multi-lingual, multi-functionality, multi-granularity text embeddings through self-knowledge distillation,” arXiv preprint arXiv:2402.03216, 2024.

[22] S.-Q. Yan, J.-C. Gu, Y. Zhu, and Z.-H. Ling, “Corrective retrieval augmented generation,” arXiv preprint arXiv:2401.15884, 2024.

[23] A. Asai, Z. Wu, Y. Wang, A. Sil, and H. Hajishirzi, “Self-RAG: Learning to retrieve, generate, and critique through self-reflection,” arXiv preprint arXiv:2310.11511, 2023.

[24] X. Ma, Y. Gong, P. He, H. Zhao, and N. Duan, “Query rewriting for retrieval-augmented large language models,” in *Proc. EMNLP*, 2023.

[25] A. Madaan et al., “Self-Refine: Iterative refinement with self-feedback,” arXiv preprint arXiv:2303.17651, 2023.

[26] S. Dhuliawala et al., “Chain-of-verification reduces hallucination in large language models,” arXiv preprint arXiv:2309.11495, 2023.

[27] L. Gao et al., “PAL: Program-aided language models,” in *Proc. ICML*, 2023.

[28] E. J. Hu et al., “LoRA: Low-rank adaptation of large language models,” in *Proc. ICLR*, 2022.

[29] Nguyen Quang Duc et al., “Towards comprehensive Vietnamese retrieval-augmented generation and large language models,” arXiv preprint arXiv:2403.01616, 2024.

[30] BKAI Foundation Models, “vietnamese-bi-encoder,” Hugging Face model card. [Online]. Available: https://huggingface.co/bkai-foundation-models/vietnamese-bi-encoder

[31] S. Es, J. James, L. Espinosa-Anke, and S. Schockaert, “Ragas: Automated evaluation of retrieval augmented generation,” in *Proc. EACL: System Demonstrations*, 2024.

[32] Nguyen Van Kiet et al., “VLSP 2021 – ViMRC challenge: Vietnamese machine reading comprehension,” arXiv preprint arXiv:2203.11400, 2022.

[33] ALQAC 2023 – Automated Legal Question Answering Competition. [Online]. Available: https://sites.google.com/view/ALQAC2023

[34] K. Papineni, S. Roukos, T. Ward, and W.-J. Zhu, “BLEU: A method for automatic evaluation of machine translation,” in *Proc. ACL*, 2002.

[35] C.-Y. Lin, “ROUGE: A package for automatic evaluation of summaries,” in *Text Summarization Branches Out (ACL Workshop)*, 2004.

[36] L. Zheng et al., “Judging LLM-as-a-judge with MT-Bench and Chatbot Arena,” in *Advances in Neural Information Processing Systems (NeurIPS), Datasets and Benchmarks Track*, 2023.

[37] J. Cohen, “A coefficient of agreement for nominal scales,” *Educational and Psychological Measurement*, vol. 20, no. 1, pp. 37–46, 1960.

[38] J. Cohen, “Weighted kappa: Nominal scale agreement provision for scaled disagreement or partial credit,” *Psychological Bulletin*, vol. 70, no. 4, pp. 213–220, 1968.

[39] B. Efron and R. J. Tibshirani, *An Introduction to the Bootstrap*. New York, NY, USA: Chapman & Hall, 1993.

[40] S. Holm, “A simple sequentially rejective multiple test procedure,” *Scandinavian Journal of Statistics*, vol. 6, no. 2, pp. 65–70, 1979.
