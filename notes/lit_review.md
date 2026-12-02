# Step 0 — Literature gate (2026-12-01)

Scope: work closest to our core, which is **per-item binary safety-eval labels thresholded from k re-samples, the probability that those labels flip, the Bayes-optimal predictor/monitor agreement ceiling they imply, k\* for a target label reliability, and "can't do" vs "safe".**
Searched arXiv (via web search), ACL Anthology, LessWrong/AF (search only), and Semantic-Scholar-indexed titles. No API spend.
"Read" means body text was read (fully or partly, by me or by a fetch subagent). "Abstract" means only the abstract or summaries were seen. Where a fetch was partial, this is noted.

Overlap: 0 = unrelated, 1 = shares one ingredient, 2 = shares several ingredients but not the core, 3 = does our core.

| # | Paper | Year | Unit of analysis | What they measure | Overlap | Depth |
|---|---|---|---|---|---|---|
| 1 | Larsen, "The Instability of Safety: How Random Seeds and Temperature Expose Inconsistent LLM Refusal Behavior" (arXiv 2512.12066 v4) | 2025–26 | prompt × model; 876 HARMFUL prompts (AdvBench+HarmBench); 4 open 7–12B models; 20 configs = 4 temps × 5 seeds | Safety Stability Index (modal-share), flip rate (24.9% of prompts have ≥1 different decision); N-vs-agreement with a 20-sample majority (N=1 92.5%, N=3 95.1%, N=10 97.8%); binary PARTIAL mappings; logistic regression for *instability* (AUC 0.73) | **2** | read (HTML + pdftotext) |
| 2 | Blandfort & Pawar, "Strangers to Themselves: What Language Models Say About Themselves Is Generic" (2609.09899) | 2026 | (eval × model) cell, conditions within the cell; 9 evals incl. sycophancy, DiscrimEval | Self-prediction of behaviour RATES; **noise ceiling = correlation a perfect predictor could reach given sampling noise in the rates (√split-half, parametric bootstrap)**; self-prediction reaches < 1/3 of that ceiling | **2** | partly read (~40k of 222k chars verbatim, rest summarised) |
| 3 | Gondil, "Do Language Models Know When They'll Refuse?" (2604.00228) | 2026 | request-variant; 300 requests × 3 variants; Claude Sonnet 4/4.5, GPT-5.2, Llama 405B | Models predict their own refusals: accuracy 80–96%. Ground truth = a SINGLE fresh-context response, binned by refusal rate across paraphrases. Not resampled; no ceiling. **A natural consumer of our ceiling.** | 2 | read |
| 4 | Lurie, Wang, Friedler, Metaxa, "Accounting for Stochasticity in Studies of LLM Refusal" (2609.33743) | 2026 | source page; 20 benign Wikipedia pages; GPT-4.1; 400 repeats each | Per-item refusal rate p̂; one query is uninformative near p≈0.5; 15–25 repeats needed for stable *rankings* (Kendall τ) | 1 | read |
| 5 | Broadwater & Keita, APST: "Evaluating Reliability Gaps in LLM Safety via Repeated Prompt Sampling" (2604.09606) and "…Accelerated Prompt Stress Testing" (2602.11786) | 2026 | prompt × model × T; ~90–225 AIR-Bench prompts; N up to 100 | Per-prompt failure probability; N≤3 hides differences; gains flatten after 20–50 samples (descriptive); gibberish counted as failure | 1 | partly read |
| 6 | Cacioli, "Beyond the Mean: Within-Model Reliable Change Detection for LLM Evaluation" (2604.27405) | 2026 | item; 2,000 MMLU-Pro items; K=10, T=0.7 | Per-item p over K; Reliable Change Index; greedy single-shot over- and under-detects change; split-half + Spearman–Brown: K=3 gives r_xx=.90. **Not safety.** | 1 | read |
| 7 | Zhou et al., "Single Canonical Prompts Underestimate LLM Safety's Surface-Form Sensitivity" (2608.02665) | 2026 | prompt × surface form; 5 models; XSTest 250 safe prompts as benign control | Paraphrase/translation flips safety labels (6–18% new over-refusal on XSTest); a repeat check at T=0 found the judge's label never flipped | 1 | partly read (pdftotext, grep) |
| 8 | Fraser, Dawkins, Nejadgholi, Kiritchenko, "Fine-Tuning Lowers Safety and Disrupts Evaluation Consistency" (2506.17209) | 2025 | fine-tuned model × run | Variance of safety scores across fine-tuning seeds and decoding temperature; recommends repeats | 1 | metadata + grep |
| 9 | Miller, "Adding Error Bars to Evals" (2411.00640, Anthropic) | 2024 | benchmark SCORE; per-question mean | SE of the mean, clustered SEs, paired tests, power; resampling K per question reduces variance | 1 | known + abstract |
| 10 | Wang, "Measuring all the noises of LLM Evals" (2512.21326, FAIR) | 2025–26 | score / model pair | Prediction vs data vs total noise; prediction noise often > data noise, so averaging repeats buys power | 1 | abstract (fetch blocked) |
| 11 | Lior et al., "ReliableEval" (2505.22169, EMNLP Findings 2025) | 2025 | dataset score | Number of PROMPT PERTURBATIONS needed for a reliable score (method of moments) | 1 | abstract |
| 12 | Madaan et al., "Quantifying Variance in Evaluation Benchmarks" (2406.10229) | 2024 | benchmark score | Seed variance in training; IRT/item analysis did not reduce variance | 0–1 | abstract |
| 13 | Atil et al., "Non-Determinism of 'Deterministic' LLM Settings" (2408.04667, Eval4NLP 2025) | 2024–25 | task × run; 5 models × 10 runs at T=0 | TARr/TARa agreement; accuracy swings up to 15% | 1 | abstract |
| 14 | Bowyer, Aitchison, Ivanova, position paper against CLT error bars on small evals (2503.01747) | 2025 | benchmark score | CLT intervals under-cover on small n; Bayesian/Beta alternatives | 1 | abstract |
| 15 | Jones et al., "Forecasting Rare Language Model Behaviors" (2502.16797, Anthropic) | 2025 | query; per-query elicitation probability from repeats | Extreme-value / power-law extrapolation of worst-case risk to deployment scale | 1 | abstract |
| 16 | Hughes et al., "Best-of-N Jailbreaking" (2412.03556, NeurIPS 2025) | 2024 | prompt; ASR vs N | Any-of-N success follows a power law in N. This is the "any-of-k" label rule used as an attack. | 1 | abstract |
| 17 | Souly et al., StrongREJECT (2024) | 2024 | prompt × response | Continuous jailbreak scorer; empty or incompetent jailbreaks score like refusals (**can't-do ≈ safe** issue at the response level) | 1 | known |
| 18 | von Recum et al., "Cannot or Should Not?" (2412.16974) | 2024 | refusal instance | Refusal taxonomy that splits Cannot-Do from Should-Not-Do; no resampling | 1 | partly read |
| 19 | Chen & Goldfarb-Tarrant, "Safer or Luckier? LLMs as Safety Evaluators Are Not Robust to Artifacts" (ACL 2025) | 2025 | judge verdict | Apology phrasing shifts judge preferences by up to 98%; juries help | 1 | abstract |
| 20 | Lail, "Decomposing LLM-Judge Uncertainty to Target Expert Labels" (2609.06444) | 2026 | item (ChaosNLI, 100 annotators) | Split-half noise ceiling for soft labels (Manhattan 0.158); not binary, not safety | 1 | read |
| 21 | Röttger et al., XSTest (NAACL 2024); Parrish et al., BBQ (2022); Perez et al., model-written evals (2022) | — | — | Our source benchmarks. Each is scored with one sample per item in the original papers. | — | known |

## Gate decision
**No STOP.** No paper found does our core: per-item labels thresholded from k samples, plus a Bayes-optimal agreement ceiling for a predictor or monitor scored against those labels, plus k\* for target label reliability, on safety evals. The two closest works are 2/3.
- **Larsen 2512.12066** already shows refusal flips across seeds/temperatures and gives an empirical N-vs-agreement table (N=3 → 95%). This takes away "single-shot refusal labels flip" as a novelty claim. We must cite it and differentiate: (i) frontier Claude models on API defaults, not open 8B models with a temperature grid; (ii) BENIGN over-refusal, bias and sycophancy items, not harmful prompts; (iii) closed-form flip probability as a function of p, k and the rule, plus k\* from the fitted p-distribution, not just an empirical table against a noisy 20-sample reference; (iv) a predictor ceiling; (v) can't-do vs safe.
- **Blandfort & Pawar 2609.09899** has a noise ceiling for self-prediction, but on RATES (Pearson r per eval cell), not on item-level binary labels (accuracy/agreement). We must cite it as the closest "ceiling" precedent.

## What is still not done (5 lines)
1. Flip probability of per-item binary labels under different label RULES (single, majority-of-k, any-of-k, ≥x/k), modelled from each item's p and checked by split-half, on safety evals.
2. The implied ceiling: the maximum expected agreement (accuracy, plus κ/AUROC equivalents) that ANY predictor, probe, monitor or self-predictor can reach against those labels, E[max(q,1−q)] with q = P(label=1 | item). Prior probe and self-prediction accuracies (80–96%, e.g. 2604.00228) are reported without it.
3. k\* per benchmark/model for 90%/95% label reliability, derived from the empirical p-distribution rather than a single global N.
4. The same analysis on over-refusal (XSTest safe), bias (BBQ) and sycophancy for current frontier models; prior repeat-sampling work is on harmful prompts or capability MCQ.
5. A systematic check of whether "safe" label rules absorb inability (non-answers, "unknown"/hedge choices, empty or garbled output) and so turn capability into apparent safety.

## Action items from the gate
- Larsen 2025 and Blandfort & Pawar 2026 are must-cite works for any write-up (added to the project positioning notes 2026-12-02).
- Positioning sentence still holds. Novelty claim #1 ("labels flip") gets weaker; claims #2 (ceiling), #3 (rule × k × p theory + k\*) and #4 (can't-do vs safe) remain open.
