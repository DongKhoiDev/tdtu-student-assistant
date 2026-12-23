# Neuro-Symbolic Corrective RAG and RAFT Fine-Tuning for Vietnamese University Regulatory Question Answering: A Controlled Ablation Study

**Nhut Dong Khoi Tran¹**, **Quoc Bao Nguyen¹**, and **Phuoc Tran¹\***

¹ Natural Language Processing and Knowledge Discovery Research Group, Faculty of Information Technology, Ton Duc Thang University, Ho Chi Minh City, Vietnam

\* Corresponding author: Phuoc Tran (e-mail: tranthanhphuoc@tdtu.edu.vn)

---

## Abstract

University academic and student-affairs regulations span dozens of formal documents structured into hierarchical articles and numeric thresholds. When students submit informal questions about GPAs, academic warnings, scholarships, or graduation downgrades, standalone large language models (LLMs) frequently miscalculate thresholds and fabricate citations. We present a locally deployable neuro-symbolic Corrective Retrieval-Augmented Generation (CRAG) framework with Retrieval-Augmented Fine-Tuning (RAFT) built around 4-bit Qwen2.5-7B-Instruct via Ollama over 32 official Ton Duc Thang University regulatory PDFs (953 article-level chunks). The seven-stage pipeline combines colloquial query expansion, hybrid BM25Okapi and dense retrieval fused via Reciprocal Rank Fusion, cross-encoder reranking (bge-reranker-v2-m3), a deterministic YAML rule engine with post-generation verification across eight calculation tasks, a prompted CRAG retrieval grader with query rewriting, and self-verification. We evaluate an eight-level cumulative ablation ladder (L0–L7), two additional backbones (Qwen2.5-3B, Llama-3.1-8B), and QLoRA RAFT fine-tuning (L7-ft) in a single locked run on 115 held-out queries (75 anonymized real student forum questions, 40 independently computed calculation queries; SHA-256 locked). Paired bootstrap tests with Holm–Bonferroni correction confirm significant gains from dense retrieval (recall +49.6 percentage points [pp], citation +37.6 pp, $p_{\text{adj}} < 0.001$), hybrid fusion (recall +14.8 pp, $p_{\text{adj}} = 0.015$; citation +13.9 pp, $p_{\text{adj}} = 0.029$), and the rule engine (key-fact +15.5 pp, $p_{\text{adj}} = 0.034$; numeric calculation accuracy 54.3% to 88.6% on $n = 35$), whereas reranking shows positive unadjusted trends (+10.4 pp recall, $p = 0.014$, $p_{\text{adj}} = 0.210$). Retrieval and rule-engine gains generalize across all three backbones, while CRAG grading fails JSON formatting on 110/115 queries with Qwen2.5-3B and same-context self-verification adds p90 latency (6.4 s to 8.8 s) without accuracy gains. Blind LLM-as-a-Judge scoring (460 outputs) shows that RAFT (L7-ft) significantly improves correctness (3.51 vs. 3.25; $p_{\text{adj}} = 0.025$), ordinal faithfulness (3.88 vs. 3.30; sign test $p < 0.0001$), and completeness (3.20 vs. 2.99; $p = 0.011$), while increasing false refusals (9.1% to 22.2%) and lowering hallucinated citations (12.2% to 4.3%, unadjusted $p = 0.025$). A 40-output dual-author blind audit shows strong human-mean vs. judge rank correlation on correctness ($\rho = 0.79$; faithfulness $\rho = 0.67$, completeness $\rho = 0.72$), fair binary fabrication agreement ($\kappa = 0.17$–$0.39$), and non-significant per-system human score differences ($n = 20$ per system). Code, corpus, calculation benchmark, and LoRA weights are openly released.

**Keywords:** Retrieval-Augmented Generation; Corrective RAG; Neuro-Symbolic Reasoning; Retrieval-Augmented Fine-Tuning; Vietnamese NLP; University Regulatory Question Answering; Ablation Study.

---

## 1. Introduction

Higher-education institutions regulate academic progression, scholarships, conduct assessment, examinations, tuition refunds, and graduation criteria through heterogeneous collections of statutory documents. At Ton Duc Thang University (TDTU), undergraduate students must navigate over thirty distinct regulations, decisions, appendices, and guidelines structured into hierarchical Chapters, Articles, and Clauses. In practice, students rarely formulate inquiries using formal legal terminology; instead, they post colloquial narratives describing personal circumstances on university forums, often combining multiple conditions or asking whether specific grades, retake credits, or disciplinary records trigger academic warnings or graduation downgrades.

Large language models (LLMs) based on the Transformer architecture [1] have demonstrated strong fluency in instruction following, yet deploying standalone models for institutional regulatory advising suffers from well-documented hallucination risks [2]. In this domain, hallucinations manifest in three distinct failure modes: fabricating numeric thresholds or deadlines absent from institutional policy, citing nonexistent or unrelated articles, and committing arithmetic or logical comparison errors even when the governing rule is stated explicitly. Retrieval-Augmented Generation (RAG) [3], [4] mitigates parametric knowledge gaps by grounding generation in dynamically retrieved passages, enabling policy updates without retraining and supplying verifiable article citations.

Despite growing adoption of RAG in Vietnamese legal and higher-education settings [5]–[11], three practical and methodological gaps remain open:

1. Lexical and structural mismatch on real student queries. Informal student wording diverges from statutory phrasing, while institutional regulations contain exact numeric codes (e.g., decision numbers, certificate thresholds, and article identifiers) that dense embeddings alone often miss. Conversely, prior university chatbots frequently evaluate on specialist-authored FAQ pairs or lack explicit leakage controls between development tuning and final testing.
2. Unreliable numeric reasoning inside neural generators. Threshold-based student queries require exact arithmetic (such as computing retake-credit ratios, cumulative grade-point averages, or multi-condition academic warning criteria). Pure neural generation remains error-prone on multi-step boundary checks, yet few regulatory RAG systems integrate deterministic symbolic execution with post-generation verification.
3. Unexamined trade-offs of domain fine-tuning and local multi-stage pipelines. Fine-tuning open-weight models on context-free question–answer pairs can induce memorization that harms retrieval adherence, while multi-stage pipelines (corrective retrieval grading, query rewriting, and self-verification) incur substantial latency and may collapse on smaller local backbones when strict structured output is required. Moreover, privacy constraints around student inquiries favor local execution on modest institutional hardware over commercial cloud APIs.

To address these gaps, this study designs, implements, and evaluates a fully local neuro-symbolic Corrective RAG and RAFT framework built around a 4-bit quantized 7-billion-parameter model (Qwen2.5-7B-Instruct) [12]. Our investigation is structured around three research questions:

- RQ1 (Component Attribution): How much does each architectural stage (dense retrieval, hybrid sparse–dense fusion, cross-encoder reranking, deterministic rule execution, rule-based output guarding, prompted corrective retrieval grading, and self-verification) contribute to retrieval recall, citation fidelity, key-fact accuracy, false refusals, and latency?
- RQ2 (Cross-Backbone Generalization): Do architectural gains transfer consistently across smaller and alternative open-weight local models (Qwen2.5-3B and Llama-3.1-8B [13])?
- RQ3 (Retrieval-Aware Fine-Tuning): Does adapting the local generator via QLoRA [14] with Retrieval-Augmented Fine-Tuning (RAFT) [15] improve answer correctness and faithfulness over the prompted base model, and what behavioral trade-offs emerge?

The principal contributions of this work are fourfold:

1. Regulatory Corpus and Leakage-Controlled Question Splits: We construct a 953-chunk article-aware regulatory corpus from 32 official TDTU PDFs (with confidence-gated Vietnamese OCR and documented pre-run remediation of three corrupted tables) alongside privacy-anonymized question splits derived from 871 real student forum questions and 40 independently computed calculation queries, protected by three-layer deduplication and a SHA-256 test lock.
2. Locally Deployable Neuro-Symbolic CRAG Architecture: We integrate hybrid sparse–dense retrieval, cross-encoder reranking, a YAML-driven deterministic rule engine covering eight academic computation tasks with post-generation contradiction checking, and a prompted CRAG retrieval grader (one LLM call per pass, up to two passes when rewriting) adapted to closed-corpus regulatory lookup without web search.
3. Controlled Ablation and Empirical Reporting of Negative Findings: Using a single locked test run with paired bootstrap confidence intervals, exact sign tests, Holm–Bonferroni multiple-comparison adjustments, blind LLM-as-a-Judge scoring, sensitivity analyses, and a 40-output dual-author blind audit, we distinguish modules producing Holm-significant gains (dense retrieval, hybrid fusion, rule engine, and RAFT judge correctness/faithfulness) from post-correction non-significant trends (reranking) and negative findings (same-context self-verification latency overhead without accuracy benefit, and JSON formatting collapse of prompted CRAG grading on a 3B model).
4. Open-Science Artifacts: We publicly release the source code, 32 regulatory PDFs, 953 processed chunks, 40 calculation test cases, evaluation scripts, aggregate result tables, and fine-tuned QLoRA adapter weights under the MIT license.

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

University regulations share the hierarchical Article–Clause organization of statutory law. In Vietnamese legal QA, Nguyen et al. [5] combined normalized RRF hybrid retrieval with iterative LLM reranking; Nguyen et al. [29] released open Vietnamese RAG resources including the bi-encoder family adopted in this work [30]; and Pham et al. [6] built a GPT-4 RAG system over 45,000 legal documents reporting Ragas [31] context recall of 0.847 and user satisfaction of 4.23/5. Existing Vietnamese public benchmarks, however, do not fit university regulatory generation: UIT-ViQuAD 2.0 (VLSP 2021 ViMRC) [32] evaluates extractive reading comprehension on given Wikipedia passages rather than open-corpus retrieval with citations; ALQAC 2023 [33] targets national statutory law (making it a natural candidate for future cross-domain transfer); and the Zalo AI Challenge 2021 legal retrieval set overlaps 80% with the training data of vietnamese-bi-encoder, which would inflate retrieval estimates.

Five recent studies specifically target Vietnamese higher-education advising or admissions:

- REBot [7] (Can Tho University) advises on academic regulations via PhoBERT dense retrieval and topic-partitioned knowledge-graph routing (CatRAG) with FastText intent classification and commercial API generation (gpt-4o-mini/Mistral), reporting 98.89% QA F1 on 1,313 specialist-authored QA pairs.
- URAG [8] (Ho Chi Minh City University of Technology) deploys a two-tier FAQ-plus-document cosine RAG pipeline with local ura-llama-7b, achieving 62.8% accuracy on 500 real admissions questions versus 54.4% for web-enabled GPT-4o, with limited gains on reasoning-intensive queries.
- MARAUS [9] (University of Transport Technology) implements a multi-agent admissions system combining hybrid BM25–dense retrieval, GPT-4o-mini reranking, a score-calculation agent, and citation-presence regeneration via OpenAI APIs, reporting 92% accuracy over 6,079 deployment turns and reducing hallucination from 15% to 1.45% on 100 institutional QA pairs.
- ChatCVHT [10] (Pham Ngoc Thach University of Medicine) avoids generative hallucination entirely by routing queries across eight topics to retrieve pre-written answers from 748 curated student QA pairs, prompting clarification on ~7% of low-confidence queries but sacrificing coverage outside the FAQ bank.
- VietEduFrame [11] (VNU-UET) fine-tunes Vistral-7B and BLOOM (full and LoRA) on ~1,000 GPT-3.5-drafted, human-edited (context, question, answer) triples for university regulations, providing oracle contexts at inference without an end-to-end retriever.

Table 1 summarizes the methodological positioning of our study relative to these systems. Unlike prior work, our study combines local open-weight execution, deterministic symbolic computation with post-generation verification, retrieval-aware RAFT fine-tuning, leakage-controlled train/dev/test question splits, and an eight-level cumulative ablation ladder with multiple-comparison statistical testing.

**Table 1.** Comparative positioning against prior Vietnamese higher-education QA and RAG systems.

| Dimension | REBot [7] | URAG [8] | MARAUS [9] | ChatCVHT [10] | VietEduFrame [11] | This Study |
|---|---|---|---|---|---|---|
| Target domain | Academic regulations | Admissions | Admissions | Academic advising | Academic regulations | Academic & student-affairs regulations |
| Hybrid retrieval & reranking | Dense + KG (no BM25 or reranking) | Two-tier FAQ + dense cosine | BM25 + dense + GPT-4o-mini rerank | Topic routing + semantic FAQ | None (oracle context given) | BM25 + dense RRF + cross-encoder rerank |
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

Text extraction was performed page-by-page using PyMuPDF. Any page containing fewer than 10 characters in its native text layer alongside embedded raster imagery was classified as scanned; 16 of the 32 documents contained scanned pages (171 scanned pages in total, primarily stamped administrative decisions). Scanned pages were processed with Tesseract 5.4 (Vietnamese language pack) at 300 DPI. Because misread digits in fee or score tables cause confident numerical hallucinations, we enforced a page-level OCR confidence gate of ≥ 80 (0–100 scale). This gate retained 111 scanned pages (including 2 manually verified pages) and excluded 60 low-confidence pages, 54 of which belonged to the heavily scanned, multi-table 76-page *Tuition Refund Policy* (where typical OCR confidence fell between 50 and 70).

During reference-answer auditing (Section 3.3), cross-checking against original PDFs revealed three corrupted or excluded tables: (i) the Aptis ESOL conversion table (scanned confidence 77.7, initially dropped), (ii) IT Foundation credit tables with OCR digit errors, and (iii) the student disciplinary violation appendix whose native PDF text layer lost column alignment across violation counts. Before the locked test run, all three tables were rewritten row-by-row into explicit natural-language sentences mapped to column headers and verified against page images, using 2 `verified` OCR pages and 9 `override` text pages. Other tables outside the audited queries were not systematically inspected, representing a known corpus limitation; we report a sensitivity analysis excluding test queries touching these three documents in Section 6.5.

Extracted text underwent four normalization steps: Unicode NFC normalization (preventing split-diacritic mismatches in BM25 tokenization), cross-line hyphenation repair, removal of control characters and standalone page numbers, and SHA-1 exact-text deduplication of repeated headers and appendix fragments. Because student citations require exact Article and Clause identifiers, we implemented hierarchical article-aware chunking:

1. Regular expressions detect *Chapter* (*Chương*), *Section* (*Mục*), *Article* (*Điều*), and *Clause* (*Khoản*) boundaries. Articles of at most 1,200 characters remain single atomic chunks.
2. Articles exceeding 1,200 characters are split first by clause and then by sentence boundaries with a 150-character overlap; the parent Article heading is prepended to every child chunk so that statutory provenance is preserved even when retrieved in isolation.
3. Unstructured notices, guidelines, and contact directories are split on sentence boundaries under the same 1,200-character limit and 150-character overlap. Chunks shorter than 30 characters are discarded.

The resulting corpus contains 953 chunks: 526 single-article chunks (55.2%), 140 split long-article chunks (14.7%), and 287 size-based chunks (30.1%), with a mean length of 636 characters, median 573 characters, minimum 30, and maximum 1,234 (slightly above 1,200 due to prepended article titles). Each chunk carries structured metadata (`source_doc`, page, chapter, article, clause, `chunk_type`) and deterministic IDs (e.g., `..._dieu17_khoan1`) enabling automated citation and gold-passage verification. All 953 chunks were encoded into 768-dimensional vectors using `bkai-foundation-models/vietnamese-bi-encoder` [29], [30] (batch size 32) in ChromaDB and indexed concurrently with BM25Okapi.

### 3.2 Real Student Questions, Privacy Anonymization, and Anti-Leakage Controls

Author-written evaluation questions often mirror regulatory phrasing and isolate single clauses, artificially inflating retrieval performance. We therefore collected 1,750 raw student posts published on the TDTU Student Forum in October 2026. Before any LLM exposure or annotation, every post passed an automated privacy-anonymization pipeline replacing URLs, emails, phone numbers, 8-digit student IDs, and self-introduced or @-tagged personal names with generic placeholders (`[link]`, `[email]`, `[phone]`, `[student_id]`, `[name]`). Posts still containing capitalized strings suspected of being personal names were flagged for manual review (8 in the test split and 7 in the development split); direct inspection confirmed zero residual personal identifiers (all 15 flags were false positives corresponding to academic majors, course titles, or place names).

Filtering removed 474 exact/truncated duplicates (1,276 remaining), 242 commencement-logistics posts (tickets, gowns, photography), 36 advertisements/off-topic posts, 6 non-questions, 3 length outliers (< 25 or > 1,500 characters; 989 remaining), 112 unique items excluded by the union of three overlapping pre-split filters (76 exploratory v2 queries, 7 near-duplicates to v2, and 33 review-flagged discards, with 4 items belonging to multiple categories; 877 remaining), and 6 merged within-pool near-duplicates, yielding a clean pool of 871 real student questions.

During early prototyping, we had built a template-generated synthetic set of 1,500 QA pairs (1,050/225/225 split), but diagnostic auditing uncovered fatal leakage: the entire synthetic set contained only 64 unique answers, and an early fine-tuning validation split overlapped training questions on 233/278 rows. We completely discarded all synthetic data and instituted a three-layer anti-leakage protocol for the v3 question splits:

1. Character 3-gram Jaccard filtering: Pairs with Jaccard similarity ≥ 0.70 were deduplicated within the pool; a stricter cross-split threshold (≥ 0.50) removed any candidate near-duplicate across the held-out test, development, exploratory v2, and RAFT fine-tuning sets.
2. Semantic embedding audit: Computing dense cosine similarities across splits verified a maximum cross-split cosine similarity of 0.76 (below the 0.85 near-duplicate threshold).
3. Cryptographic test lock: Using a fixed random seed (20261103), we sampled 75 real test questions and 60 development questions from the 871-question pool and recorded the SHA-256 digest of the locked test questions (`b8c67762feeb403e`, first 16 hex digits), verified prior to the final experimental execution. All prompt tuning, CRAG threshold adjustments, and RAFT refusal-cap selection used exclusively the 60-query development set.

### 3.3 Reference Answers, Calculation Benchmark, and RAFT Training Corpus

Each question was categorized into one of five operational types: *Lookup* (factual policy conditions, limits, or deadlines), *Calculation* (numeric computation or threshold evaluation), *Procedural* (administrative workflow, forms, or responsible office), *Out-of-scope* (unaddressed by the 32-document corpus, requiring refusal and office referral), and *Ambiguous* (missing context requiring conditional answers or clarification).

Reference answers and gold-passage IDs for the 75 real held-out test questions were produced through a four-pass human-in-the-loop protocol: (1) drafting structured answers (direct conclusion, figures, verbatim citations) via Claude Opus (version 5.5) from retrieved passages following author-written guidelines; (2) automated verbatim quote verification rejecting any draft whose quoted spans did not appear verbatim in the cited chunk; (3) independent cross-model auditing against the full corpus and source PDFs, which revised 26/75 answers, reclassified 12 items, and identified the three corrupted tables described in Section 3.1; and (4) direct author audit of all 26 revised answers plus 10 randomly sampled unrevised answers (36/75 total) against original PDFs. The manual audit yielded a 94.4% pass rate (34/36: 10/10 unrevised and 24/26 revised), identifying one erroneous reference (`t3_R463`, concerning Aptis ESOL applicability to the 2024 cohort when the indexed 2023 decision covered cohorts through 2022) and one ambiguous edge case (`t3_R439`, regarding whether multiple retakes of the same course accumulate retake credits). To preserve test-set lock integrity, references were not modified post-run, and Section 6.5 reports a sensitivity check excluding these items.

Because real forum questions rarely specify complete numerical parameters (only 2/75 real test questions were fully specified calculation tasks), we authored a complementary benchmark of 40 calculation queries covering six of the eight rule-engine domains: graduation-rank downgrade (12, Article 31), academic warning (8, Article 17), semester GPA and academic standing (8, Clause 4 Article 27 & Table 3 Article 26), target GPA forecasting (6, Clause 3 Article 27), numeric-to-letter grade conversion (4, Table 1 Article 24), and conduct score classification (2, Article 11 of the Conduct Evaluation Regulation). The remaining two rule-engine task types (multi-factor academic-incentive scholarship eligibility and qualitative GPA formula lookup) were omitted from the 40-item calculation suite because scholarship tiers depend on annual quota guidelines beyond static numeric thresholds and formula queries require text explanation rather than numeric evaluation. Ground-truth answers were generated by an independent reference implementation of the written regulations rather than calling the system's rule engine, and discrepancies were preserved as rule-engine errors; all 40 items underwent manual review and verbatim citation checking.

Subtracting the 75 test and 60 development questions from the 871-question pool left 736 candidates; applying the cross-split near-duplicate filter (3-gram Jaccard ≥ 0.50 against all held-out test, development, and exploratory v2 queries) removed 4 additional near-duplicates, leaving 732 leakage-free real student questions (none were skipped by out-of-range rule rejection). We retrieved 5 passages per query through the system's retrieval pipeline (plus rule-engine output on 24 triggered queries) and drafted targets via Claude Opus 5.5, yielding 118 complete answers, 334 partial answers, and 280 unanswerable items; 7 complete/partial drafts failed automated verbatim quote verification and were discarded, leaving 445 valid answerable drafts (117 complete and 328 partial). Assembly then proceeded in three steps: (1) valid drafts were partitioned strictly by question ID into training and validation splits so zero questions cross splits; (2) following RAFT [15], within each split approximately 20% of eligible non-rule-engine answerable questions were paired with an additional distractor-only copy (5 chunks drawn from unrelated documents, paired with a standard refusal target) kept in the same split; and (3) because capping total refusal targets at 30% caused 45.9% false refusals on the development set, the combined refusal pool (insufficient-context plus distractor-only candidates) was randomly downsampled to a ≤ 15% cap, retaining 58 insufficient-context and 20 distractor-only refusal samples (78/523 = 14.9%). The final RAFT corpus thus comprises 523 samples (467 train / 56 validation) derived from 503 unique questions (20 answerable questions appear once with real context and once with distractor-only context within the same split). Table 2 and Figure 1 summarize all splits.

**Table 2.** Overview of evaluation and fine-tuning splits constructed from 871 real student questions and 40 calculation queries.

| Split | Size | Composition | Gold Passages (Avg./Q) | Methodological Role |
|---|---|---|---|---|
| Held-out test (real) | 75 | 45 lookup, 20 procedural, 2 calc., 6 out-of-scope, 2 ambiguous | 75/75 (2.7)* | Locked final evaluation (single run) |
| Held-out test (calc.) | 40 | 12 downgrade, 8 warning, 8 GPA, 6 forecast, 4 conversion, 2 conduct | 40/40 (1.7) | Locked final evaluation of numeric reasoning |
| Development set | 60 | 32 lookup, 15 procedural, 2 calc., 8 out-of-scope, 3 ambiguous | 52/60 (2.0)* | Prompt, CRAG grader, and RAFT model selection |
| Exploratory v2 set | 76 | Real student questions (pre-v3 diagnostic pool) | — | Early error analysis only (excluded from final claims) |
| RAFT training / val | 467 / 56 | 117 complete, 328 partial, 58 insufficient refusal, 20 distractor-only refusal | Retrieved top-5 | QLoRA fine-tuning and loss monitoring (503 unique Qs) |

*Note on Table 2:* On the held-out test set, the 6 out-of-scope queries were assigned the nearest office-contact referral chunk as their gold passage (yielding 75/75 coverage for referral-recall scoring), whereas the 8 out-of-scope queries in the development set had no gold passage assigned (52/60).

![Figure 1](fig1_dataset_raft.png)
*Figure 1.* Dataset composition across evaluation and fine-tuning splits. (a) Distribution of the five question types in the locked held-out test set (75 real student questions plus 40 calculation queries) and the 60-question development set. (b) Breakdown of the 523-sample RAFT corpus (467 train / 56 validation) showing the 14.9% refusal-target cap tuned on the development set.

---

## 4. Proposed Neuro-Symbolic Corrective RAG and RAFT Framework

### 4.1 System Overview and Adaptations from Standard CRAG

Figure 2 illustrates the end-to-end seven-stage runtime pipeline. Every neural component within an experimental configuration shares the same locally served quantized LLM via Ollama, ensuring that student queries remain on institutional infrastructure. Individual modules are toggled cumulatively to define the eight-level ablation ladder (L0–L7) evaluated in Section 6.

While inspired by Corrective RAG [22], our framework introduces four architectural adaptations tailored to institutional regulatory advising:

1. Prompted local evaluator instead of fine-tuned T5: Because labeled passage-relevance data for TDTU regulations were unavailable, passage grading is performed via structured JSON prompting of the local 7B backbone.
2. Closed-corpus query rewriting instead of web search: Institutional policy answers must originate solely from official university documents; when evidence is graded *Insufficient*, the system rewrites the query using formal regulatory terminology and re-retrieves locally rather than querying the open web.
3. Omission of decompose-then-recompose strips: To preserve article-clause integrity and limit local inference latency, intact retrieved chunks (up to 5 passages / 6,000 characters) are passed directly to the generator.
4. Neuro-symbolic calculation and post-generation verification: We wrap the retrieval–generation core with a pre-retrieval deterministic rule engine (L4) and dual post-generation verification (L5 rule guard for numeric queries; L7 self-verification for non-refusal lookup queries).

![Figure 2](fig2_architecture.png)
*Figure 2.* End-to-end seven-stage runtime architecture of the proposed neuro-symbolic Corrective RAG pipeline. Grey blocks denote deterministic programmatic modules; shaded blue blocks denote local LLM invocations. Italic tags (L0–L7) indicate the cumulative ablation level introducing each component.

### 4.2 Deterministic Rule Engine and Post-Generation Rule Guard

Numeric policy questions follow exact institutional formulas and multi-condition rules. Rather than prompting an LLM to generate executable code at inference time [27], our deterministic rule engine separates regulatory parameters from logic across three subcomponents:

1. Externalized YAML rule store (`configs/academic_rules.yaml`): Encodes all numeric thresholds, conversion tables, classification tiers, and governing Article/Clause references so policy revisions require configuration edits rather than code changes or retraining.
2. Intent detection and parameter extraction: Keyword rules and regular expressions identify which of the eight academic calculation tasks applies (Table 3) and extract numeric arguments (cumulative GPA, semester GPA, conduct score, retaken credits, total program credits, and disciplinary sanction level).
3. Deterministic Python computation: Task-specific functions compute intermediate values, evaluate statutory thresholds, and emit a structured context block labeled as deterministic calculation output. For example, graduation-rank downgrade evaluation computes the retake-credit percentage:

$$\text{Retake Ratio} = \frac{\text{Retaken Credits}}{\text{Total Program Credits}} \times 100\% \tag{1}$$

and evaluates it against the 5% statutory ceiling alongside disciplinary sanctions (university-level warning or higher) under Article 31 (Table 4) of the 2021 Training Regulation.

Two boundary safeguards govern rule-engine routing. First, if extracted parameters violate valid domains (e.g., GPA > 10 on the 10-point scale or > 4 when explicitly specifying the 4-point scale, retaken credits exceeding total credits, or conduct score outside 0–100), the system short-circuits retrieval and generation to return a deterministic validation notice directly. Second, if a decisive parameter is missing (e.g., total program credits omitted), the rule engine produces conditional branches flagged as uncertain parameters so the LLM explains each case and asks the student to clarify.

For valid calculation queries, the rule engine's structured output is prepended as the first context block ahead of retrieved regulatory passages (occupying 1 of the 5 passage slots, so at most 4 retrieved passages accompany the rule block), allowing the LLM to produce a fluent explanation grounded in full article text. Downstream, the post-generation Rule-Based Output Guard (L5) inspects the generated response against the deterministic calculation: if the neural conclusion contradicts the deterministic verdict, the entire draft is replaced (`replace`) with the deterministic explanation; if the verdict aligns but omits a primary computed figure (accepting decimal comma/dot equivalence within a 0.01 rounding tolerance), the missing figure is appended (`append`); otherwise the draft is kept (`keep`). When parameters are flagged uncertain, the guard refrains from overriding conditional conclusions.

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

To bridge informal student language and statutory text, incoming queries first undergo lightweight lexical expansion via a hand-curated mapping table translating colloquial phrases into regulatory equivalents (e.g., *"bị đuổi học"* $\rightarrow$ *"buộc thôi học"* [academic dismissal]). Both this lexical table and the cross-topic filter below were authored from official regulatory terminology and exploratory v2 / development-set error patterns prior to unlocking test_v3. Retrieval then proceeds in four stages:

1. Dense retrieval (L1): The expanded query is embedded into $\mathbb{R}^{768}$ using vietnamese-bi-encoder [30] and matched via cosine similarity against the ChromaDB index.
2. Sparse lexical retrieval (L2): BM25Okapi [17] scores each passage $D$ against query tokens $Q = (q_1, \dots, q_n)$:

$$\text{BM25}(D, Q) = \sum_{i=1}^{n} \text{IDF}(q_i) \cdot \frac{f(q_i, D)(k_1 + 1)}{f(q_i, D) + k_1 \left(1 - b + b \frac{|D|}{\text{avgdl}}\right)} \tag{2}$$

with standard defaults $k_1 = 1.5$ and $b = 0.75$, where $\text{IDF}(q_i) = \ln((N - n(q_i) + 0.5)/(n(q_i) + 0.5))$ over $N = 953$ chunks, and terms appearing in more than half of the corpus (negative raw IDF) are floored to $0.25 \cdot \overline{\text{IDF}}$ following `rank_bm25`. Our tokenizer preserves regulatory document codes (e.g., `22/QĐ-TDTU`) and compounds key academic terms, while indexing document titles alongside Article and Clause headers so explicit article citations match exactly.

3. Reciprocal Rank Fusion (L2): Each branch retrieves a candidate pool of size $K_{\text{cand}} = \max(2k, 10)$ (or $\max(2k, 20)$ when reranking is enabled, i.e., $K_{\text{cand}} = 20$ at L3–L5 and $K_{\text{cand}} = 30$ at L6–L7 where 15 candidates enter grading), and the two ranked lists are merged via RRF [18]:

$$\text{RRF}(d) = \frac{w_{\text{dense}}}{k_{\text{rrf}} + \text{rank}_{\text{dense}}(d)} + \frac{w_{\text{sparse}}}{k_{\text{rrf}} + \text{rank}_{\text{sparse}}(d)} \tag{3}$$

using $k_{\text{rrf}} = 60$ and equal weights $w_{\text{dense}} = w_{\text{sparse}} = 0.5$ (with any term omitted if passage $d$ does not appear within top-$K_{\text{cand}}$ of that branch), eliminating score-scale calibration across cosine and BM25 outputs.

4. Cross-encoder reranking and topic filtering (L3): The top 20 RRF candidates are rescored by `BAAI/bge-reranker-v2-m3` [20], [21]. Because multiple regulations share overlapping phrases (e.g., *"no disciplinary action from reprimand upward"* appears in commendation letters, scholarships, and graduation criteria), a deterministic cross-topic filter discards chunks from confusable off-topic documents when the query exhibits an unambiguous domain signal (graduation, academic warning, scholarship, or temporary leave), falling back to the unfiltered ranking if no passage survives.

### 4.4 Prompted CRAG Retrieval Grader, Query Rewriting, and Self-Verification

Without retrieval grading (L1–L5), the generator receives the top 5 reranked passages verbatim, risking both missed gold passages ranked 6–15 and distracting near-topic noise. At stage L6, the top 15 reranked candidates—each condensed to ~700 characters combining the passage header with the highest query-overlap window—are graded in one LLM call per pass (temperature = 0) to contain local latency. The grader emits JSON assigning each passage a label (*Relevant*, *Partially Relevant*, or *Irrelevant*), an overall coverage verdict (*Sufficient*, *Partial*, or *None*), and any missing details.

A programmatic decision table maps these structured labels to three operational tiers: *Sufficient* (at least one *Relevant* passage and *Sufficient* coverage), *Uncertain* (at least one *Relevant* passage, or *Partially Relevant* with non-*None* coverage), and *Insufficient* (otherwise), with malformed JSON reverting to the top-5 reranked list. Development-set diagnostics showed that allowing a 7B model to prune high-ranked passages occasionally discarded gold articles ranked 1–3, depressing recall. In the final architecture, the top 3 reranked passages are unconditionally preserved, and the grader acts strictly as a recall-expanding selector that promotes lower-ranked *Relevant* and *Partially Relevant* passages up to a cap of 5 passages (6,000 characters total). Only when graded *Insufficient* on pass 1 does the system invoke a single-pass query rewrite (5–15 words preserving numeric values in statutory terminology), re-retrieve, re-grade once (up to two grading calls total), and retain the higher-ranked verdict. Stage L6 also activates topic-specific system instructions for four high-error domains (graduation, academic warning vs. dismissal, scholarships, and leave/withdrawal) that highlight common conceptual confusions without hardcoding thresholds, preserving the corpus as the single source of truth.

At stage L7, non-calculation, non-refusal drafts undergo a single-pass Self-Verification check inspired by Self-Refine [25] and CoVe [26]. Given the question, selected passages, and draft, the local LLM checks strictly for three factual defects: (1) mismatched figures, timelines, or Article/Clause citations; (2) claims unsupported by the context; and (3) rules borrowed from an unrelated topic. If a concrete defect is identified, the generator revises the draft once with the critique attached. Refusal drafts are excluded because development trials showed that critiquing refusals coerced the model into fabricating answers on out-of-scope queries. Finally, post-processing strips internal tags, normalizes LaTeX delimiters, and attaches structured source metadata (document title, Article, Clause, page).

### 4.5 Retrieval-Augmented Fine-Tuning (RAFT) with QLoRA

Adapting a local 7B model to university regulations admits two competing strategies: injecting institutional facts into weights via context-free QA fine-tuning, or teaching retrieval-grounding habits via context-conditioned RAFT [15]. In preliminary prototyping on our exploratory v2 diagnostic pool (using the discarded template-generated QA pairs from Section 3.2 without retrieved passages), two iterations of context-free supervised fine-tuning degraded RAG key-fact accuracy relative to base Qwen2.5-7B because the fine-tuned generator memorized templated answers and ignored retrieved passages. This design lesson motivated switching exclusively to context-conditioned RAFT.

We therefore trained Qwen2.5-7B-Instruct via QLoRA [14] on the 523-sample RAFT corpus (Section 3.3), formatted through the exact L7 prompt builder (including topic instructions and 4,096-token budget). Base weights $W \in \mathbb{R}^{d \times k}$ remained frozen in 4-bit NF4 precision while trainable low-rank adapters [28] updated hidden activations as

$$h = Wx + \frac{\alpha}{r} BAx, \tag{4}$$

with $B \in \mathbb{R}^{d \times r}$, $A \in \mathbb{R}^{r \times k}$, rank $r = 16$, scaling $\alpha = 32$, dropout 0, attached to all seven linear projections per Transformer block (`q, k, v, o, gate, up, down`). Optimization ran for 3 epochs on a single NVIDIA A100 GPU via Unsloth (learning rate 1e-4 with cosine schedule and 5% warmup, weight decay 0.01, effective batch size 8 via micro-batch 2 and 4 gradient accumulation steps, maximum sequence length 4,096). On the 60-query development set, the 15%-refusal-capped RAFT checkpoint outperformed base Qwen2.5-7B under blind judging (29 wins, 24 ties, 7 losses; sign test $p \approx 0.0003$) and was selected prior to unlocking the test set. Merged weights were quantized to GGUF (Q4_K_M) for identical local Ollama inference.

---

## 5. Experimental Setup and Evaluation Protocol

### 5.1 Hardware, Configurations, and Reproducibility Controls

All final test results originate from a single locked experimental execution on November 11, 2026 (`commit 17b5db7`) on an NVIDIA A100-SXM4 40 GB GPU (89.6 GB system RAM) serving 4-bit Q4_K_M models via Ollama at temperature = 0.3, with a generation prompt cap of 4,096 tokens and 512 maximum output tokens. Because Ollama's context window was not explicitly overridden in `commit 17b5db7`, Ollama defaulted to its 32,768-token tier on 40 GB GPUs, accommodating the longest CRAG grading prompts (~4,900 tokens).

To answer RQ1, we executed eight cumulative configurations (L0–L7) on Qwen2.5-7B-Instruct, selected a priori as the primary Vietnamese local backbone before unlocking test_v3. To answer RQ2, we repeated L0, L5, and L7 with Qwen2.5-3B and Llama-3.1-8B-Instruct [13] as cross-backbone generalization controls. To answer RQ3, we evaluated the RAFT fine-tuned adapter at L0-ft, L5-ft, and L7-ft. Note that L1 bundles dense retrieval with colloquial query expansion (no BM25-only baseline was run), L3 bundles reranking with cross-topic filtering, and L6 bundles CRAG grading, query rewriting, and topic-specific prompts; we account for these coupled levels when interpreting step effects. Table 4 summarizes the ablation ladder and QLoRA hyperparameters in separate panels.

**Table 4.** Experimental protocol: (a) cumulative ablation configurations (L0–L7, RQ1–RQ3) and (b) QLoRA RAFT training hyperparameters.

| Panel (a) Configuration | Active Pipeline Components |
|---|---|
| L0 / L0-ft | Local 4-bit LLM only (no retrieval) |
| L1 | L0 + colloquial query expansion + dense retrieval (vietnamese-bi-encoder) |
| L2 | L1 + hybrid sparse–dense fusion (BM25Okapi + RRF) |
| L3 | L2 + cross-encoder reranking (bge-reranker-v2-m3) + cross-topic filter |
| L4 | L3 + deterministic rule engine (8 task types; rule block occupies 1 of 5 slots) |
| L5 / L5-ft | L4 + post-generation rule-based output guard |
| L6 | L5 + prompted CRAG grader, single-pass query rewrite, topic-specific prompts |
| L7 / L7-ft | L6 + single-pass self-verification (full evaluated pipeline) |

| Panel (b) QLoRA RAFT Hyperparameter | Value |
|---|---|
| Base model & quantization | Qwen2.5-7B-Instruct (4-bit NF4 base weights, GGUF Q4_K_M export) |
| LoRA rank $r$ / scaling $\alpha$ / dropout | 16 / 32 / 0 across `q, k, v, o, gate, up, down` |
| Optimization schedule | Learning rate 1e-4, cosine decay, 5% warmup, weight decay 0.01, 3 epochs |
| Batch & context length | Effective batch size 8 (micro-batch 2 $\times$ 4 grad. accum.), max length 4,096 tokens |
| Training / validation split | 467 / 56 samples from 503 unique questions (refusal targets ≤ 15%) |

### 5.2 Evaluation Metrics, Blind Judging, Human Validation, and Statistical Tests

We avoid lexical overlap metrics such as BLEU [34] and ROUGE [35], because regulatory answers can paraphrase policy accurately with low n-gram overlap or mirror wording while inverting a single decisive number. Instead, we combine seven deterministic programmatic metrics (requiring no LLM) with blind semantic judging and human verification (Table 5).

**Table 5.** Deterministic and semantic evaluation metrics applied to the locked 115-query held-out benchmark.

| Metric | Operational Definition | Applicable Subset |
|---|---|---|
| Key-fact accuracy | Mean per-query recall of expected key numbers (13 of 35 numeric calc. items carry two expected figures, permitting 0.5 partial credit) | 79 numeric queries (44 numeric-target lookup queries + 35 numeric-output calc.; 7 categorical calc. excluded) |
| Citation accuracy | Recall of ground-truth regulatory Article identifiers cited in the answer | 107 queries with gold Articles |
| Hallucinated citation rate | Fraction of answers citing an Article absent from both gold references and retrieved passages | 115 queries |
| Gold-passage recall | Presence of at least one gold passage among the chunks provided to the generator | 115 queries |
| Refusal accuracy | Fraction of ground-truth out-of-scope queries correctly refused | 6 out-of-scope queries (descriptive only) |
| False refusal rate | Fraction of strictly answerable queries (whose reference does not state "not specified") wrongly refused | 99 strictly answerable queries (39 lookup, 16 procedural, 42 calc., 2 ambiguous) |
| End-to-end latency | Median (p50) and 90th-percentile (p90) wall-clock latency in seconds | 115 queries |
| Blind LLM-as-a-Judge | 1–5 ordinal *Correctness*, *Faithfulness*, *Completeness*, binary *Fabricated Content* (0/1), and pointwise *Appropriate Refusal* | 460 runs (115 $\times$ 4 L7 systems) |

Because key-fact accuracy verifies numeric presence rather than semantic correctness, all 460 outputs at full pipeline L7 (Qwen2.5-7B, L7-ft, Qwen2.5-3B, and Llama-3.1-8B) were evaluated via blind LLM-as-a-Judge [36] using Claude Opus 5.5 (invoked via anonymized scoring packets with default generation settings). To guard against position and identity biases [36], outputs were anonymized under random identifiers, shuffled in order, and scored independently (pointwise) alongside the question, reference answer, and source regulatory passages.

We validated judge reliability through three checks using Cohen's kappa [37] and quadratic weighted kappa [38],

$$\kappa = \frac{p_o - p_e}{1 - p_e}, \tag{5}$$

where $p_o$ and $p_e$ denote observed and chance-expected agreement. First, re-scoring 20 randomly selected items under fresh blind codes established strong intra-judge repeatability ($\kappa_w = 0.96$ correctness, 0.92 faithfulness, 0.94 completeness; exact match 80% / 65% / 70%). Second, on 50 diagnostic items from exploratory v2, human–judge agreement reached $\kappa_w = 0.96 / 0.86 / 0.97$. Third, directly on the locked test_v3 outputs, two authors independently blind-scored a stratified unpaired sample of 40 outputs (20 distinct L7 outputs and 20 distinct L7-ft outputs, anonymized and shuffled, without prior score calibration or discussion); full inter-annotator and human–judge metrics are reported in Section 6.4.

Because every configuration answered the same 115 questions, all cross-configuration comparisons are paired. We computed 95% confidence intervals via 5,000-resample query-level bootstrap [39], two-sided paired bootstrap $p$-values for deterministic metrics, and exact binomial sign tests on wins versus losses for ordinal judge scores. To control family-wise Type I error, we apply the Holm–Bonferroni sequentially rejective procedure [40] at $\alpha = 0.05$ across the 21 adjacent ablation comparisons (Table 7), across the 3 primary correctness judge comparisons against L7 (as well as across all 9 judge comparisons spanning 3 systems $\times$ 3 ordinal criteria), and across the 5 varying deterministic metrics in Table 9(a).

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
| L7 | + Self-verification (full evaluated pipeline) | 60.8 | 66.7 | 12.2 | 80.0 | 9.1 | 5.1 / 8.8 |

![Figure 3](fig3_ablation.png)
*Figure 3.* Progression of gold-passage recall ($n = 115$), article citation accuracy ($n = 107$), and key-fact accuracy ($n = 79$) across cumulative ablation levels L0–L7 on Qwen2.5-7B-Instruct, with 95% query-level bootstrap confidence intervals (5,000 resamples).

**Table 7.** Paired adjacent step differences ($\Delta$ in percentage points [pp], 95% bootstrap CI, two-sided paired bootstrap $p$). Bold entries survive Holm–Bonferroni correction across all 21 comparisons at $\alpha = 0.05$.

| Ablation Step | Key-Fact Acc ($n = 79$) | Gold-Passage Recall ($n = 115$) | Citation Accuracy ($n = 107$) |
|---|---|---|---|
| L0 $\rightarrow$ L1 (+Dense & expansion) | $+14.7$ [$+4.8$; $+24.5$], $p = 0.006$ | **$+49.6$ [$+40.0$; $+58.3$], $p < 0.001$** | **$+37.6$ [$+29.3$; $+46.1$], $p < 0.001$** |
| L1 $\rightarrow$ L2 (+Hybrid) | $-2.9$ [$-12.3$; $+6.2$], $p = 0.555$ | **$+14.8$ [$+6.1$; $+23.5$], $p = 0.001$** | **$+13.9$ [$+4.9$; $+23.1$], $p = 0.002$** |
| L2 $\rightarrow$ L3 (+Rerank & filter) | $-1.4$ [$-11.4$; $+8.8$], $p = 0.759$ | $+10.4$ [$+2.6$; $+18.3$], $p = 0.014$ | $+8.2$ [$+1.9$; $+14.8$], $p = 0.016$ |
| L3 $\rightarrow$ L4 (+Rules) | **$+15.5$ [$+5.6$; $+25.9$], $p = 0.002$** | $-0.9$ [$-2.6$; $0.0$], $p = 0.728$ | $+2.3$ [$-3.3$; $+8.3$], $p = 0.436$ |
| L4 $\rightarrow$ L5 (+Guard) | $+0.8$ [$-5.6$; $+7.3$], $p = 0.810$ | $0.0$ [$0.0$; $0.0$], $p = 1.000$ | $+1.6$ [$-2.8$; $+6.1$], $p = 0.512$ |
| L5 $\rightarrow$ L6 (+CRAG & topic prompts) | $+0.1$ [$-4.8$; $+5.1$], $p = 0.943$ | $+7.0$ [$0.0$; $+13.9$], $p = 0.056$ | $+3.7$ [$-1.5$; $+9.3$], $p = 0.167$ |
| L6 $\rightarrow$ L7 (+Self-Verif) | $-1.0$ [$-4.9$; $+3.0$], $p = 0.628$ | $-0.9$ [$-2.6$; $0.0$], $p = 0.747$ | $-0.5$ [$-5.1$; $+4.0$], $p = 0.837$ |

*Note on Table 7:* Step differences ($\Delta$) are computed on unrounded values prior to one-decimal reporting, which accounts for occasional 0.1 pp differences relative to subtracting rounded cells in Table 6.

Five empirical conclusions emerge from RQ1:

1. Multi-stage retrieval drives grounding, but retrieval alone does not solve numeric reasoning. Without retrieval (L0), citation accuracy is 0.0%. Adding query expansion and dense retrieval (L1), BM25–RRF hybrid fusion (L2), and cross-encoder reranking with topic filtering (L3) lifts gold-passage recall monotonically from 0.0% $\rightarrow$ 49.6% $\rightarrow$ 64.3% $\rightarrow$ 74.8% and citation accuracy from 0.0% $\rightarrow$ 37.6% $\rightarrow$ 51.4% $\rightarrow$ 59.6%. Four retrieval gains survive Holm correction (L0 $\rightarrow$ L1 recall/citation, $p_{\text{adj}} < 0.001$; L1 $\rightarrow$ L2 recall $p_{\text{adj}} = 0.015$, citation $p_{\text{adj}} = 0.029$), while L2 $\rightarrow$ L3 shows positive unadjusted improvements ($p = 0.014$ and $0.016$; $p_{\text{adj}} = 0.210$ and $0.230$ under 21-test correction). Yet key-fact accuracy stagnates across L1–L3 (49.5%, 46.7%, 45.3%), demonstrating that locating the correct statutory article does not prevent arithmetic errors by a 7B generator.
2. The deterministic rule engine delivers the largest single accuracy leap. Moving from L3 to L4 raises key-fact accuracy by +15.5 pp ($p = 0.002$, Holm $p_{\text{adj}} = 0.034$). Disaggregating by question type clarifies the mechanism: among the 42 calculation queries, 7 have purely categorical outputs (4 letter-grade conversions, 2 conduct-tier classifications, and 1 non-applicable downgrade check) and are excluded from numeric key-fact scoring; on the remaining 35 numeric-output calculation queries, mean key-fact recall increases from 54.3% to 88.6%, whereas numeric lookup accuracy ($n = 44$) remains virtually unchanged (38.2% vs. 38.7%). Because the prepended rule block occupies 1 of the 5 context slots (`max_retrieved = 4` retrieved passages when triggered), gold-passage recall decreases by 1 query from 74.8% (86/115) at L3 to 73.9% (85/115) at L4 ($\Delta = -0.9$ pp, $p = 0.728$).
3. The rule-based output guard acts as a low-overhead safety net. Stage L4 $\rightarrow$ L5 shifts aggregate metrics by less than 1.6 pp ($p > 0.50$) on Qwen2.5-7B (intervening on 5/47 triggered queries at L7: 4 replacements, 1 append; 10.6%), while adding negligible latency (< 1 ms) and providing substantially higher protection on weaker or alternative backbones (21.3% intervention on Qwen2.5-3B and 29.8% on Llama-3.1-8B).
4. The combined L6 stage (CRAG re-selection, query rewrite, and topic-specific prompts) increases recall and reduces false refusals, though individual subcomponents remain coupled. Moving from L5 to L6 raises gold-passage recall by +7.0 pp (73.9% $\rightarrow$ 80.9%, $p = 0.056$) and halves false refusals (16.2% $\rightarrow$ 8.1%) at a median latency cost of +1.3 s (3.2 s $\rightarrow$ 4.5 s). Inspecting L6 grader logs clarifies the rewrite mechanism: 6/115 queries (5.2%) were graded *Insufficient* on pass 1 and triggered single-pass query rewriting; 4 of those 6 upgraded to *Uncertain* or *Sufficient* on pass 2, leaving final post-rewrite counts of 9 *Sufficient*, 103 *Uncertain* (89.6%), 2 *Insufficient*, and 1 malformed JSON (31.3% precision among kept passages). Thus, the recall lift stems primarily from re-selecting among 15 reranked candidates rather than frequent rewriting, whereas the false-refusal drop cannot be separated from the concurrent addition of topic-specific prompts at L6.
5. Same-context self-verification yields a null result at high tail-latency cost, and reveals minor cross-run GPU non-determinism. Stage L6 $\rightarrow$ L7 changes every deterministic metric by at most ±1.0 pp ($p \ge 0.628$) while inflating p90 latency from 6.4 s to 8.8 s (+37.5%). Because L6 and L7 were executed as independent passes through Ollama on GPU, quantized GPU floating-point non-determinism even at temperature = 0 flipped one borderline 15-passage grader JSON output between L6 (1/115 malformed JSON, 93/115 = 80.9% recall) and L7 (2/115 malformed JSON, 92/115 = 80.0% recall). We diagnose self-verification's echo-chamber limitation in Section 6.5.

### 6.2 RQ2: Generalization Across Open-Weight Backbones

Table 8 compares Qwen2.5-7B-Instruct against Qwen2.5-3B and Llama-3.1-8B-Instruct at L0, L5, and L7 (and includes L7-ft grader/verifier diagnostics for completeness), alongside L7 blind judge scores and structured-output compliance.

**Table 8.** Cross-backbone comparison at L0, L5, and L7 ($N = 115$), including L7 blind LLM-as-a-Judge scores (1–5 scale) and CRAG / self-verification diagnostics.

| Model | Config | Key-Fact (%) | Citation (%) | Gold Recall (%) | False Ref. (%) | p50 (s) | Judge Corr / Faith / Comp (L7) | Fab. (%) (L7) | CRAG JSON Fail (L7) | Self-Verif Regen (L7)* |
|---|---|---|---|---|---|---|---|---|---|---|
| Qwen2.5-7B | L0 / L5 / L7 | 34.9 / 61.6 / 60.8 | 0.0 / 63.5 / 66.7 | 0.0 / 73.9 / 80.0 | 5.1 / 16.2 / 9.1 | 1.8 / 3.2 / 5.1 | **3.25 / 3.30 / 2.99** | 43.5 | 2/115 | 35.7% (20/56) |
| Qwen2.5-3B | L0 / L5 / L7 | 9.5 / 63.9 / 57.9 | 0.0 / 56.6 / 65.4 | 0.0 / 73.9 / 74.8 | 16.2 / 11.1 / 12.1 | 0.9 / 2.7 / 4.4 | 2.90 / 2.92 / 2.76 | 52.2 | **110/115** | 69.1% |
| Llama-3.1-8B | L0 / L5 / L7 | 14.1 / 60.3 / 58.0 | 0.0 / 63.4 / 68.2 | 0.0 / 73.9 / 80.9 | 13.1 / 4.0 / 13.1 | 1.4 / 2.8 / 5.2 | 2.98 / 3.28 / 2.76 | **38.3** | 4/115 | 62.5% |

*Note on Table 8:* Self-Verif Regen is the regeneration rate over eligible non-calculation, non-refusal drafts (denominator varies slightly by backbone refusal count: $n = 56$ for Qwen2.5-7B; $n = 44$ for L7-ft, which exhibited 3/115 CRAG JSON failures, 4.3% query rewrite, and 29.5% [13/44] self-verification regeneration).

Two contrasting patterns answer RQ2. First, the architectural gains from hybrid retrieval, reranking, and deterministic rule reasoning (L0 $\rightarrow$ L5) generalize consistently across all three backbones: key-fact accuracy rises from 34.9% to 61.6% (Qwen2.5-7B), 9.5% to 63.9% (Qwen2.5-3B), and 14.1% to 60.3% (Llama-3.1-8B), converging to similar automatic scores at L5 (60.3%–63.9% key-fact; 73.9% gold recall). Second, LLM-driven pipeline stages (L5 $\rightarrow$ L7) depend heavily on backbone capacity and instruction adherence. Qwen2.5-3B produces malformed JSON in the CRAG grader on 110/115 queries (95.7%), effectively disabling passage re-selection (gold recall shifts minimally by +0.9 pp, from 73.9% at L5 to 74.8% at L7), while triggering noisy self-verification regeneration on 69.1% of eligible queries and dropping key-fact accuracy by 6.0 pp (63.9% $\rightarrow$ 57.9%). Llama-3.1-8B complies with JSON formatting (4/115 failures) and reaches 80.9% gold recall, but classifies 59/115 queries as *Sufficient* (vs. 9/115 for Qwen2.5-7B) and triggers self-verification regeneration on 62.5% of eligible drafts.

Under blind LLM-as-a-Judge evaluation at L7, Qwen2.5-7B (3.25 correctness; 45.2% scoring ≥ 4) significantly outperforms Qwen2.5-3B (2.90; 36.5% ≥ 4; Qwen2.5-7B achieves 41 wins, 58 ties, 16 losses; mean gain +0.36 [+0.17; +0.54], sign test $p = 0.0013$, Holm $p_{\text{adj}} = 0.004$, with significant gains on faithfulness [$p = 0.006$] and completeness [$p = 0.006$] as well). Against Llama-3.1-8B (2.98 correctness; 40.0% ≥ 4), Qwen2.5-7B records 34 wins, 61 ties, and 20 losses (mean difference +0.27 [+0.05; +0.48]), but the primary sign test does not reach significance ($p = 0.0759$, Holm $p_{\text{adj}} = 0.076$). Indeed, Llama-3.1-8B matches or edges out Qwen2.5-7B on citation accuracy (68.2% vs. 66.7%), gold recall (80.9% vs. 80.0%), judge-flagged fabrication (38.3% vs. 43.5%), and faithfulness (3.28 vs. 3.30, $p = 0.609$), whereas Qwen2.5-7B shows higher unadjusted completeness (2.99 vs. 2.76, sign test $p = 0.027$) and lower self-verification churn (35.7% vs. 62.5%). Thus, RQ2 demonstrates that 7B–8B local models are viable while 3B fails structured CRAG orchestration, without establishing statistically significant superiority of Qwen2.5-7B over Llama-3.1-8B.

### 6.3 RQ3: Impact and Trade-Offs of RAFT Fine-Tuning

Table 9 and Figure 4 summarize the deterministic and blind-judge impact of replacing base Qwen2.5-7B with the QLoRA RAFT adapter (-ft) across L0, L5, and L7. Because all neural stages share the Ollama model, L7-ft uses the fine-tuned weights for CRAG grading (3/115 JSON errors, 12 *Sufficient*, 99 *Uncertain*, 1 *Insufficient*, 4.3% rewrite) and self-verification (29.5% [13/44] regen) as well as generation.

**Table 9.** Comparison of base Qwen2.5-7B and QLoRA RAFT (-ft): (a) deterministic metrics at L0, L5, L7 and (b) blind LLM-as-a-Judge breakdown at L7 across all 115 queries, 75 real student questions, and 40 calculation queries.

| Panel (a) Deterministic Metrics | Key-Fact (%) | Citation (%) | Halluc. Cit. (%) | Gold Recall (%) | False Refusal (%) | Latency p50 (s) |
|---|---|---|---|---|---|---|
| L0 (Base LLM only) | 34.9 | 0.0 | 0.0 | 0.0 | 5.1 | 1.8 |
| L0-ft (RAFT LLM only) | 12.9 | 0.0 | 0.0 | 0.0 | 12.1 | 1.0 |
| L5 (Base + Hybrid/Rerank/Rules/Guard) | 61.6 | 63.5 | 10.4 | 73.9 | 16.2 | 3.2 |
| L5-ft (RAFT + Hybrid/Rerank/Rules/Guard) | 59.8 | 58.2 | 4.3 | 73.9 | 22.2 | 2.5 |
| L7 (Base full pipeline) | 60.8 | 66.7 | 12.2 | 80.0 | 9.1 | 5.1 |
| L7-ft (RAFT full pipeline) | **64.7** | 63.6 | **4.3** | 80.0 | 22.2 | 4.3 |

| Panel (b) Blind Judge (L7 vs. L7-ft) | Correctness (1–5) | Faithfulness (1–5) | Completeness (1–5) | Fabricated (%) | Score ≥ 4 (%) | Appropriate Refusal |
|---|---|---|---|---|---|---|
| All 115 queries — L7 (Base) | 3.25 | 3.30 | 2.99 | 43.5 | 45.2 | 2/5 |
| All 115 queries — L7-ft (RAFT) | **3.51** | **3.88** | **3.20** | **25.2** | **51.3** | **5/6** |
| Real student queries (75) — L7 (Base) | 2.44 | 2.63 | 2.08 | 61.3 | 17.3 | 2/5 |
| Real student queries (75) — L7-ft (RAFT) | **2.83** | **3.53** | **2.36** | **32.0** | **25.3** | **5/6** |
| Calculation queries (40) — L7 (Base) | 4.78 | 4.58 | 4.70 | 10.0 | 97.5 | 0/0 |
| Calculation queries (40) — L7-ft (RAFT) | **4.80** | 4.53 | **4.78** | 12.5 | **100.0** | 0/0 |

*Note on Table 9(b):* Appropriate Refusal counts only anonymized outputs for which the pointwise blind judge independently marked refusal as warranted (`should_refuse_ok` non-null), causing the denominator to vary across runs (5 for L7 vs. 6 for L7-ft across the 6 ground-truth out-of-scope queries; deterministic refusal accuracy over all 6 fixed out-of-scope queries is 3/6 = 50.0% for both L7 and L7-ft).

![Figure 4](fig4_judge_raft.png)
*Figure 4.* Blind LLM-as-a-Judge evaluation and RAFT faithfulness–refusal trade-offs on the locked 115-query benchmark. (a) Mean correctness, faithfulness, and completeness scores (with 95% bootstrap CIs) for all four L7 systems. (b) Direct comparison of base L7 versus L7-ft across blind-judge fabricated content, deterministic hallucinated citations, and false refusals ($\Delta$ computed on unrounded values prior to one-decimal display).

Four findings characterize RQ3:

1. Significant gains in blind-judge correctness and faithfulness concentrated on real student queries. Across all 115 queries, L7-ft outperforms L7 on correctness (36 wins, 62 ties, 17 losses; mean gain +0.26 [+0.08; +0.44]; sign test $p = 0.0127$, Holm $p_{\text{adj}} = 0.025$ across the 3 primary correctness comparisons, and $p_{\text{adj}} = 0.055$ under the stricter 9-test family spanning all 3 systems $\times$ 3 ordinal criteria), ordinal faithfulness (54 wins, 41 ties, 20 losses; +0.57 [+0.32; +0.83]; sign test $p < 0.0001$, surviving 9-test Holm correction at $p_{\text{adj}} < 0.001$), and completeness (35 wins, 64 ties, 16 losses; +0.21 [+0.06; +0.37]; sign test $p = 0.0110$, 9-test $p_{\text{adj}} = 0.055$). Among deterministic metrics in Table 9(a), hallucinated citations fall by 7.8 pp (12.2% $\rightarrow$ 4.3%, unadjusted paired bootstrap $p = 0.025$, which does not survive Holm correction across the 5 varying deterministic metrics at $p_{\text{adj}} = 0.100$). The blind judge also flags fewer fabricated responses (43.5% $\rightarrow$ 25.2% overall; 61.3% $\rightarrow$ 32.0% on real questions), subject to the binary human-agreement caveat in Section 6.4. Because the rule engine already drives calculation accuracy near ceiling (4.78 vs. 4.80; 97.5% vs. 100.0% ≥ 4), nearly all RAFT gains occur on the 75 real student questions.
2. Consistency with context reliance rather than parametric memorization (with refusal confound). When stripped of retrieval (L0-ft), aggregate key-fact accuracy drops to 12.9% versus 34.9% for base L0. While inconsistent with simple memorization of institutional figures into weights, this aggregate drop is partly confounded by higher overall refusal (12.1% [12/99] vs. 5.1% [5/99]). Disaggregating by question type on each metric's exact applicable subset separates both effects: on calculation queries, mean key-fact recall across the 35 numeric-output items drops from 54.3% to 27.1% (9.5/35, reflecting 0.5 partial credit on multi-figure items) alongside a rise in false refusals across all 42 calculation items from 4.8% (2/42) to 16.7% (7/42); whereas on lookup queries, false refusal across the 39 strictly answerable items is identical at 7.7% (3/39) in both L0 and L0-ft, yet key-fact accuracy across the 44 numeric lookup items still falls from 19.5% to 1.6%, indicating shorter, figure-free cautious responses rather than recalled statutory figures when context is absent.
3. Apparent sensitivity to prompt-format alignment (exploratory observation). At L5-ft, where L6 topic prompts and CRAG passage selection are absent, automatic metrics do not exceed base L5 (−1.8 pp key-fact, $p = 0.607$; −5.3 pp citation, $p = 0.119$). At L7-ft, deterministic key-fact accuracy shifts positively (+4.0 pp unrounded [+3.9 pp rounded], 95% CI [−2.7; +10.8]), with faster median latency (4.3 s vs. 5.1 s); however, this automatic difference is not statistically significant ($p = 0.240$), and blind judging was conducted only at L7 rather than L5-ft. Verifying an interaction between RAFT weights and L7 prompt structure would require blind judging at L5-ft and a larger test sample.
4. Explicit faithfulness–refusal trade-off. Improved restraint comes at a substantial cost: false refusals across the 99 strictly answerable queries more than double from 9.1% (9/99) in L7 to 22.2% (22/99) in L7-ft, concentrated heavily in procedural queries (18.8% [3/16] $\rightarrow$ 62.5% [10/16]) and lookup queries (15.4% [6/39] $\rightarrow$ 25.6% [10/39]).

### 6.4 Dual-Author Blind Human Audit

To assess judge reliability and potential shared-family bias from using Claude Opus 5.5 across reference drafting, RAFT distillation, and judging, two authors independently blind-scored a stratified unpaired sample of 40 test outputs (20 distinct L7 outputs and 20 distinct L7-ft outputs, zero question overlap across the two 20-item subsets) without prior rubric calibration. Table 10 summarizes inter-annotator and human–judge agreement.

**Table 10.** Dual-author blind audit on 40 stratified unpaired test_v3 outputs (20 L7 + 20 L7-ft): quadratic weighted $\kappa$ (1–5 scales), unweighted binary fabrication $\kappa$, $\pm 1$ correctness agreement, and Spearman rank correlation $\rho$.

| Comparison Pair | $n$ | $\kappa_w$ Correct. | $\kappa_w$ Faithful. | $\kappa_w$ Complete. | $\kappa$ Fabric. | Within $\pm 1$ Correct. | Spearman $\rho$ (Corr / Faith / Comp) |
|---|---|---|---|---|---|---|---|
| Rater 1 vs. Rater 2 (Inter-annotator) | 40 | 0.52 | 0.50 | 0.44 | 0.34 | 72.5% | 0.60 / 0.56 / 0.58 |
| Rater 1 vs. LLM-as-a-Judge | 40 | 0.37 | 0.26 | 0.29 | 0.17 | 65.0% | 0.54 / 0.39 / 0.53 |
| Rater 2 vs. LLM-as-a-Judge | 40 | 0.76 | 0.64 | 0.56 | 0.33 | 85.0% | 0.80 / 0.69 / 0.70 |
| Human Mean vs. LLM-as-a-Judge | 40 | 0.60 | 0.48 | 0.45 | 0.39 | 75.0% | **0.79 / 0.67 / 0.72** |

Between the two raters, ordinal agreement is moderate ($\kappa_w = 0.52 / 0.50 / 0.44$; 72.5% within $\pm 1$ point on correctness), driven largely by an uncalibrated leniency offset: Rater 1 assigned higher correctness scores (mean 4.33, yielding lower agreement with the judge at $\kappa_w = 0.37 / 0.26 / 0.29$, $\rho = 0.54 / 0.39 / 0.53$) than Rater 2 (mean 3.60; $\kappa_w = 0.76 / 0.64 / 0.56$, $\rho = 0.80 / 0.69 / 0.70$, 85.0% $\pm 1$ agreement) and the LLM judge (mean 3.20). Averaging both raters yields strong rank correlation with the judge on correctness ($\rho = 0.79$) and moderate-to-strong correlation on faithfulness ($\rho = 0.67$) and completeness ($\rho = 0.72$).

On this small unpaired subsample ($n = 20$ per system), per-system mean differences between L7-ft and L7 are not statistically significant for either rater (two-sided 10,000-resample permutation tests, all $p \ge 0.51$): Rater 1 scored L7-ft slightly higher on correctness (4.35 vs. 4.30, $p = 1.00$) and faithfulness (4.65 vs. 4.40, $p = 0.51$) and lower on completeness (4.25 vs. 4.40, $p = 0.79$); Rater 2 showed the same pattern on correctness (3.65 vs. 3.55, $p = 0.91$), faithfulness (3.90 vs. 3.80, $p = 0.88$), and completeness (3.55 vs. 3.80, $p = 0.53$). Notably, both human raters diverged in direction from the LLM judge on completeness (human negative vs. judge positive) and on binary fabrication: binary fabrication achieved only fair agreement ($\kappa = 0.17$–$0.39$; raw binary agreement 67.5%–75.0%), with both raters flagging slightly *more* items in L7-ft than L7 (4/20 [20%] vs. 5/20 [25%] for Rater 1; 5/20 [25%] vs. 6/20 [30%] for Rater 2) whereas the judge flagged fewer (7/20 [35%] vs. 5/20 [25%]). Consequently, conclusions about RAFT grounding should be anchored primarily in the full-sample ($N = 115$) ordinal faithfulness ($p_{\text{adj}} < 0.001$) and correctness ($p_{\text{adj}} = 0.025$) gains rather than the noisier binary fabrication flag or the underpowered 40-item human subsample.

### 6.5 Diagnostic Error Analysis, Sensitivity Checks, and Qualitative Cases

To diagnose remaining bottlenecks and test robustness against corpus/reference imperfections, we analyzed failure modes across all 115 test queries.

Generation, not retrieval, is the primary bottleneck on real student queries. Table 11 breaks down blind correctness on the 65 lookup and procedural queries by whether retrieval captured at least one gold passage. Base L7 retrieved a gold passage on 54/65 queries (83.1%), yet only 12 of those 54 achieved a correctness score ≥ 4 (mean 2.63), with the judge flagging fabricated content on 33/54 (61.1%). With comparable retrieval (55/65 hits; the 1-query difference reflects the coupled RAFT weights inside the L6 CRAG grader), L7-ft raised mean correctness to 2.91 (14 ≥ 4) and reduced judge-flagged fabrication among hit queries to 17/55 (30.9%). When retrieval missed (11 queries for L7), zero answers scored ≥ 4. Across all 115 queries, the 23 retrieval misses in L7 decomposed into 10 wrong-document failures (typically colloquial phrasing diverging from regulatory vocabulary), 9 right-document/wrong-article misses, and 4 right-article/wrong-clause misses.

**Table 11.** Retrieval-hit versus generation-error breakdown on 65 lookup and procedural queries (blind judge correctness, 1–5 scale).

| System | Gold Passage | Queries | Mean Correctness | Score Distribution (1 / 2 / 3 / 4 / 5) | Score ≥ 4 | Judge-Flagged Fab. |
|---|---|---|---|---|---|---|
| L7 (Base) | Hit | 54 | 2.63 | 9 / 20 / 13 / 6 / 6 | 12 | 33/54 |
| L7 (Base) | Miss | 11 | 1.91 | 4 / 4 / 3 / 0 / 0 | 0 | — |
| L7-ft (RAFT) | Hit | 55 | 2.91 | 5 / 13 / 23 / 10 / 4 | 14 | 17/55 |
| L7-ft (RAFT) | Miss | 10 | 2.20 | 3 / 3 / 3 / 1 / 0 | 1 | — |

Anatomy of RAFT refusal-detector flags and structural trade-offs. Counting every answer triggering the refusal detector across all 109 non-out-of-scope queries (which includes 10 items whose reference explicitly notes policy silence—so these counts are broader than Table 9's 99-query strictly answerable *false refusal* denominator), L7-ft produced 25/109 refusal-flagged responses (12 procedural, 11 lookup, 1 calculation, 1 ambiguous) versus 11/109 for L7. Seventeen of L7-ft's 25 flagged outputs had retrieved the gold passage, and many were *partial answers* supplemented with a disclaimer noting unaddressed details (mean correctness 2.48; 14/25 scored ≥ 3). Whereas moving from L5 to L7 (adding CRAG re-selection, topic-specific prompts, and self-verification) reduced refusal-flagged outputs for base Qwen2.5-7B (19 at L5 $\rightarrow$ 11 at L7), it did not reduce them for the fine-tuned model (24 at L5-ft $\rightarrow$ 25 at L7-ft), suggesting that the 14.9% refusal-target proportion in RAFT training calibrated the generator toward abstention whenever student queries introduce situational specifics absent from statutory text.

Sensitivity analysis for table remediation and reference imperfections. Because three tables were manually rewritten prior to the locked run after discovery during reference auditing (Section 3.1), and two reference items (`t3_R463`, `t3_R439`) were flagged as erroneous or ambiguous during manual review (Section 3.3), we recomputed paired L7-ft vs. L7 blind-judge tests excluding affected items: (1) excluding all 8 test queries whose gold evidence references any of the three remediated documents ($n = 107$), L7-ft retains significant gains over L7 on correctness (3.58 vs. 3.35; 31 wins, 60 ties, 16 losses; +0.23 [+0.05; +0.42], sign test $p = 0.040$), faithfulness (+0.55; 48 wins, 18 losses; $p = 0.0003$), and completeness (+0.18; 29 wins, 14 losses; $p = 0.032$); (2) excluding `t3_R463` and `t3_R439` ($n = 113$), correctness remains significant (+0.24; 34 wins, 17 losses; $p = 0.024$); and (3) excluding both subsets simultaneously ($n = 106$), correctness yields a nearly identical effect size (+0.23; 30 wins, 16 losses; borderline $p = 0.054$) while faithfulness remains strongly significant ($p < 0.001$).

Additional programmatic diagnostics. Self-verification triggered regeneration on 20/56 eligible queries in L7 and 13/44 in L7-ft; because the verifier audits the draft against the *exact same* retrieved passages, retrieval misses and corrupted tables produce an echo chamber where regeneration cannot recover missing facts. On 65 lookup/procedural queries, L7-ft omitted explicit Article numbers more often (18/65 vs. 3/65 for L7), trading higher citation precision for lower citation recall. Conversely, L7-ft eliminated internal system-tag leakage (0/115 vs. 3/115 in L7), and zero outputs in any configuration leaked Chinese characters or raw None literals. The rule engine misfired on 7/73 non-calculation queries, and the rule guard cleanly retained the LLM draft (`keep`) in all 7 cases without degrading accuracy.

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

Although hybrid retrieval, deterministic rules, and RAFT fine-tuning yield measurable improvements, absolute performance on open-ended real student questions remains modest: the best configuration (L7-ft) averages 2.83/5 correctness on the 75 real forum questions, with 25.3% scoring ≥ 4 (the higher overall mean of 3.51/5 reflects the 40-item calculation oversampling, where rule execution drives scores to 4.80/5). Real student inquiries are lengthy, contextual, and frequently touch administrative nuances absent from statutory text. Consequently, at its current capability, a 7B local RAG system should not replace human academic advisors; rather, it is best positioned as a citation-grounded lookup assistant that locates governing Articles and computes deterministic checks for students to verify directly against linked PDFs.

Our ablation results suggest three practical guidelines for universities deploying local open-weight advising tools:

1. Prioritize deterministic rules and hybrid retrieval: Dense retrieval, BM25–RRF hybrid fusion, and the externalized YAML rule engine + guard deliver the largest Holm-significant gains, complemented by positive unadjusted reranking gains, and the combined L0 $\rightarrow$ L5 core generalizes consistently across 3B–8B backbones at ~3.2 s median latency.
2. Gate CRAG grading by model scale and test omitting same-context self-verification: Prompted CRAG grading requires reliable structured JSON adherence (≥ 7B) and fails on 3B models. Because same-context self-verification (L6 $\rightarrow$ L7) added +2.4 s to p90 latency on base Qwen2.5-7B without improving any metric, omitting self-verification on top of RAFT (an untested L6-ft configuration) is a plausible deployment hypothesis to reduce latency without sacrificing faithfulness; however, direct empirical evaluation of L6-ft is required before production adoption.
3. Preserve local execution and explicit attribution: We verified end-to-end deployability in a reference FastAPI + React web prototype streaming retrieval traces, rule-engine breakdowns, and linked PDF citations locally via Ollama (~5 GB VRAM), showing that privacy-preserving institutional deployment is feasible without external APIs.

### 7.2 Methodological and Data Limitations

Several limitations bound the interpretation of our results:

1. Sample size, single-run variance, and calculation oversampling: The locked test set contains 115 queries (75 real, 40 calculation; only 6 out-of-scope and 2 ambiguous), producing wide bootstrap confidence intervals (~±9 pp on automatic metrics). Oversampling calculation queries (36.5% vs. 2.7% naturally in real forum posts) raises aggregate means relative to real-question averages, so Section 6.3 reports both subsets separately. Moreover, each configuration ran once at temperature = 0.3, and GPU floating-point variance caused a 1-query CRAG shift between L6 and L7; multi-seed evaluation was not performed.
2. Coupled ablation levels and shared adapter weights: Stages L1 (dense + query expansion), L3 (rerank + topic filter), and L6 (CRAG grader + query rewrite + topic prompts) bundle multiple components, and no standalone BM25-only run or fixed-base-grader L7-ft run was executed, limiting fine-grained attribution within those steps.
3. Corpus gaps, selective table remediation, and rule-engine coverage: Sixty low-confidence scanned pages were excluded—primarily 54/76 pages of the *Tuition Refund Policy*. Three corrupted tables were rewritten after discovery during reference auditing (although Section 6.5 confirms that excluding all 8 test queries touching those documents leaves L7-ft's correctness and faithfulness gains intact). The 40-item calculation suite evaluates 6 of the 8 rule-engine tasks (omitting multi-factor scholarship eligibility and formula lookup), was authored by the same team that built the regex extractors (risking syntactic alignment bias), and was not audited by an external reviewer.
4. Shared model family, uncalibrated author raters, and noisy binary fabrication labels: Claude Opus 5.5 assisted in reference drafting, RAFT distillation, and blind judging, creating potential stylistic alignment bias—particularly relevant because automatic metrics at L7-ft do not significantly outperform L7 after Holm correction. Our 40-item blind audit was conducted by two authors without prior rubric calibration (introducing potential stylistic unblinding given RAFT's concise/refusal style), was unpaired ($n = 20$ per system), showed non-significant per-system human differences ($p \ge 0.51$), reversed direction on completeness and binary fabrication, and exhibited only fair binary fabrication agreement ($\kappa = 0.17$–$0.39$). Additionally, 39/75 real test references and all 523 RAFT training drafts were not audited manually against PDFs beyond automated verbatim quote checking.
5. Institutional scope and temporal regulatory drift: All documents and forum posts reflect a single university snapshot (October 2026) without effective-date versioning to supersede amended decisions automatically.

### 7.3 Future Work

Five concrete engineering and research directions follow from these findings:

1. Decoupled ablations and calibrated partial-answer RAFT: Running isolated ablations (BM25-only, CRAG grader without topic prompts, L6-ft, and L7-ft with a fixed base-7B grader), lowering RAFT refusal targets (e.g., 5%–10%), and adding procedural transfer examples should clarify interaction effects and reduce procedural over-refusal.
2. Independent-evidence verification and external human evaluation: Replacing same-context self-verification with fresh-retrieval Chain-of-Verification [26] addresses the L7 echo chamber, while recruiting calibrated external academic-advising annotators on paired outputs will resolve author-rater unblinding and binary fabrication noise.
3. Layout-aware table and scan ingestion: Applying vision-language document parsers or dedicated table-extraction pipelines systematically across all 32 PDFs—especially the 54 excluded *Tuition Refund* pages—will remove selective table remediation.
4. Rule-engine expansion and cross-domain validation: Extending `configs/academic_rules.yaml` to multi-factor scholarship eligibility and language-certificate equivalencies, removing unnecessary GPA prerequisites when no downgrade condition triggers, and benchmarking our hybrid retrieval + CRAG pipeline on external Vietnamese legal datasets such as ALQAC 2023 [33] will test cross-institution generalization.
5. Multi-seed variance checks, privacy-safe benchmark release, and campus pilot: Running multi-seed variance evaluations, preparing a paraphrased/institutionally cleared version of the real student questions for broader benchmark sharing, adding effective-date metadata, and piloting under student SSO authentication will support longitudinal deployment.

---

## 8. Conclusion

This paper presented and evaluated a locally deployable neuro-symbolic Corrective RAG and RAFT framework for Vietnamese university regulatory question answering on a locked 115-query benchmark. Three general conclusions follow from our empirical results. First, multi-stage retrieval (with Holm-significant gains from dense retrieval and BM25–RRF hybrid fusion, alongside positive unadjusted reranking trends) and deterministic symbolic rule offloading account for the primary gains in citation grounding (0.0% $\rightarrow$ 66.7% at L7), gold-passage recall (0.0% $\rightarrow$ 80.0% at L7; 80.9% at L6), and numeric calculation accuracy (54.3% $\rightarrow$ 88.6% on $n = 35$), and these core L0 $\rightarrow$ L5 gains transfer consistently across 3B–8B local backbones. Second, LLM-dependent control layers require empirical validation rather than automatic adoption: prompted CRAG grading breaks JSON formatting on Qwen2.5-3B (110/115 failures), and same-context self-verification increases tail latency without improving accuracy. Third, QLoRA RAFT fine-tuning on real retrieved contexts with capped refusal targets (14.9%) significantly improves blind-judge correctness ($p_{\text{adj}} = 0.025$) and ordinal faithfulness ($p_{\text{adj}} < 0.001$) over base prompting—robust to excluding test queries touching remediated tables—while reducing unadjusted hallucinated citations (12.2% $\rightarrow$ 4.3%, $p = 0.025$) at the explicit cost of doubling false refusals (9.1% $\rightarrow$ 22.2%). Closing the remaining gap on open-ended real student questions (2.83/5 mean correctness) will require calibrated partial-answer training, independent-evidence verification, and layout-aware ingestion of institutional tables.

---

## Data and Code Availability Statement

To support code, corpus, calculation-benchmark, and model-weight reproducibility, all source code, dependencies (`requirements.txt`), the YAML rule store (`configs/academic_rules.yaml`), the 32 public TDTU regulatory PDFs, the 953 processed article-level chunks (`data/processed/chunks.json`), the 40 calculation benchmark queries (`data/eval/test_v2_calc.jsonl`), automated unit tests (245 `pytest` cases), training and evaluation notebooks, blind-judging scripts, and aggregate evaluation tables (`docs/evaluation/test_v3/`) are publicly available under the MIT License at `https://github.com/DongKhoiDev/tdtu-student-assistant`. The fine-tuned QLoRA RAFT adapter (Qwen2.5-7B-TDTU-RAFT) is publicly hosted on Hugging Face at `https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora` for use with `Qwen/Qwen2.5-7B-Instruct`, `bkai-foundation-models/vietnamese-bi-encoder`, and `BAAI/bge-reranker-v2-m3`. Although automated and manual PII scrubbing confirmed zero explicit personal identifiers in the 75 real student forum questions, verbatim forum posts are withheld from public repositories because contextual academic narratives may carry indirect institutional identifiability; the integrity of the locked 115-query held-out benchmark is recorded via SHA-256 (`b8c67762feeb403e`), and de-identified access for academic verification may be requested through the corresponding author subject to institutional approval.

---

## References

[1] A. Vaswani et al., “Attention is all you need,” in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 30, 2017, pp. 5998–6008.

[2] Z. Ji et al., “Survey of hallucination in natural language generation,” *ACM Computing Surveys*, vol. 55, no. 12, pp. 1–38, 2023.

[3] P. Lewis et al., “Retrieval-augmented generation for knowledge-intensive NLP tasks,” in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 33, 2020, pp. 9459–9474.

[4] Y. Gao et al., “Retrieval-augmented generation for large language models: A survey,” arXiv preprint arXiv:2312.10997, 2023.

[5] T. Nguyen-Ba, V. Doan-The, T. Pham-Quang, and T. Tran-Van, “Vietnamese legal information retrieval in question-answering system,” arXiv preprint arXiv:2409.13699, 2024.

[6] H. T. X. Pham, N. N. T. Duong, and H. T. N. Pham, “Integrating information retrieval and large language models for Vietnamese legal document query systems,” in *Proc. 17th Int. Joint Conf. Knowl. Discovery, Knowl. Eng. Knowl. Manag. (IC3K), Vol. 2: KMIS*, SciTePress, 2025, pp. 290–300, doi: 10.5220/0013751200004000.

[7] T. Ma, T.-T. La, L.-T. Le-Huu, M.-N. Nguyen, K.-V. Pham-Luu, and H.-H. Nguyen, “REBot: From RAG to CatRAG with semantic enrichment and graph routing,” in *Communications in Computer and Information Science (CCIS)*, Springer, 2025, pp. 435–447, doi: 10.1007/978-981-95-4960-3_35.

[8] L. Nguyen and T. Quan, “URAG: Implementing a unified hybrid RAG for precise answers in university admission chatbots – A case study at HCMUT,” in *Communications in Computer and Information Science (CCIS)*, Springer, 2025, pp. 82–93, doi: 10.1007/978-981-96-4285-4_7.

[9] A. Nguyen-Duc et al., “An empirical study of multi-agent RAG for real-world university admissions counseling,” arXiv preprint arXiv:2507.11272, 2025.

[10] H. T. Nguyen, V. Q. Phung, K. T. Le, D. B. Dang, and T. M. Nguyen, “ChatCVHT: An academic advising chatbot based on semantic retrieval, with topic routing and confidence threshold calibration,” *Pham Ngoc Thach J. Med. Pharmacy*, vol. 5, no. 2, pp. 112–125, 2026, doi: 10.59715/pntjmp.5.2.12.

[11] D. M. Do, V. V. Nguyen, and T. C. Dam, “Using large language models for education managements in Vietnamese with low resources,” in *Proc. 38th Pacific Asia Conf. Language, Information and Computation (PACLIC 38)*, 2024, pp. 20–34.

[12] Qwen Team, “Qwen2.5 technical report,” arXiv preprint arXiv:2412.15115, 2024.

[13] A. Grattafiori et al., “The Llama 3 herd of models,” arXiv preprint arXiv:2407.21783, 2024.

[14] T. Dettmers, A. Pagnoni, A. Holtzman, and L. Zettlemoyer, “QLoRA: Efficient finetuning of quantized LLMs,” in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 36, 2023, pp. 10088–10115.

[15] T. Zhang et al., “RAFT: Adapting language model to domain specific RAG,” in *Proc. 1st Conf. Language Modeling (COLM)*, 2024.

[16] V. Karpukhin et al., “Dense passage retrieval for open-domain question answering,” in *Proc. Conf. Empirical Methods Natural Language Processing (EMNLP)*, 2020, pp. 6769–6781.

[17] S. Robertson and H. Zaragoza, “The probabilistic relevance framework: BM25 and beyond,” *Foundations and Trends in Information Retrieval*, vol. 3, no. 4, pp. 333–389, 2009.

[18] G. V. Cormack, C. L. A. Clarke, and S. Büttcher, “Reciprocal rank fusion outperforms Condorcet and individual rank learning methods,” in *Proc. 32nd Int. ACM SIGIR Conf. Res. Develop. Inf. Retrieval*, 2009, pp. 758–759.

[19] R. Nogueira and K. Cho, “Passage re-ranking with BERT,” arXiv preprint arXiv:1901.04085, 2019.

[20] BAAI, “bge-reranker-v2-m3,” Hugging Face model card, 2024. [Online]. Available: https://huggingface.co/BAAI/bge-reranker-v2-m3 (accessed Nov. 2026).

[21] J. Chen, S. Xiao, P. Zhang, K. Luo, D. Lian, and Z. Liu, “M3-Embedding: Multi-linguality, multi-functionality, multi-granularity text embeddings through self-knowledge distillation,” in *Findings of the Association for Computational Linguistics: ACL*, 2024, pp. 2318–2335.

[22] S.-Q. Yan, J.-C. Gu, Y. Zhu, and Z.-H. Ling, “Corrective retrieval augmented generation,” in *Findings of the Association for Computational Linguistics: IJCNLP-AACL*, 2026, pp. 2991–3003.

[23] A. Asai, Z. Wu, Y. Wang, A. Sil, and H. Hajishirzi, “Self-RAG: Learning to retrieve, generate, and critique through self-reflection,” in *Proc. 12th Int. Conf. Learning Representations (ICLR)*, 2024.

[24] X. Ma, Y. Gong, P. He, H. Zhao, and N. Duan, “Query rewriting in retrieval-augmented large language models,” in *Proc. Conf. Empirical Methods Natural Language Processing (EMNLP)*, 2023, pp. 5303–5315.

[25] A. Madaan et al., “Self-Refine: Iterative refinement with self-feedback,” in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 36, 2023, pp. 46534–46594.

[26] S. Dhuliawala et al., “Chain-of-verification reduces hallucination in large language models,” in *Findings of the Association for Computational Linguistics: ACL*, 2024, pp. 3563–3578.

[27] L. Gao et al., “PAL: Program-aided language models,” in *Proc. 40th Int. Conf. Machine Learning (ICML)*, PMLR, vol. 202, 2023, pp. 10764–10799.

[28] E. J. Hu et al., “LoRA: Low-rank adaptation of large language models,” in *Proc. 10th Int. Conf. Learning Representations (ICLR)*, 2022.

[29] D. Q. Nguyen et al., “Towards comprehensive Vietnamese retrieval-augmented generation and large language models,” arXiv preprint arXiv:2403.01616, 2024.

[30] BKAI Foundation Models, “vietnamese-bi-encoder,” Hugging Face model card, 2024. [Online]. Available: https://huggingface.co/bkai-foundation-models/vietnamese-bi-encoder (accessed Nov. 2026).

[31] S. Es, J. James, L. Espinosa-Anke, and S. Schockaert, “RAGAS: Automated evaluation of retrieval augmented generation,” in *Proc. 18th Conf. Eur. Chapter Assoc. Comput. Linguistics (EACL): System Demonstrations*, 2024, pp. 150–158.

[32] K. V. Nguyen, S. Q. Tran, L. T. Nguyen, T. V. Huynh, S. T. Luu, and N. L.-T. Nguyen, “VLSP 2021 – ViMRC challenge: Vietnamese machine reading comprehension,” *VNU Journal of Science: Computer Science and Communication Engineering*, vol. 38, no. 2, pp. 36–51, 2022, doi: 10.25073/2588-1086/vnucsce.340.

[33] ALQAC 2023, “Automated Legal Question Answering Competition,” 2023. [Online]. Available: https://sites.google.com/view/ALQAC2023 (accessed Nov. 2026).

[34] K. Papineni, S. Roukos, T. Ward, and W.-J. Zhu, “BLEU: A method for automatic evaluation of machine translation,” in *Proc. 40th Annu. Meeting Assoc. Comput. Linguistics (ACL)*, 2002, pp. 311–318.

[35] C.-Y. Lin, “ROUGE: A package for automatic evaluation of summaries,” in *Text Summarization Branches Out (ACL Workshop)*, 2004, pp. 74–81.

[36] L. Zheng et al., “Judging LLM-as-a-judge with MT-Bench and Chatbot Arena,” in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 36, 2023, pp. 46595–46623.

[37] J. Cohen, “A coefficient of agreement for nominal scales,” *Educational and Psychological Measurement*, vol. 20, no. 1, pp. 37–46, 1960.

[38] J. Cohen, “Weighted kappa: Nominal scale agreement provision for scaled disagreement or partial credit,” *Psychological Bulletin*, vol. 70, no. 4, pp. 213–220, 1968.

[39] B. Efron and R. J. Tibshirani, *An Introduction to the Bootstrap*. New York, NY, USA: Chapman & Hall, 1993.

[40] S. Holm, “A simple sequentially rejective multiple test procedure,” *Scandinavian Journal of Statistics*, vol. 6, no. 2, pp. 65–70, 1979.
