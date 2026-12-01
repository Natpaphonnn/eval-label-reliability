# How stable are item-level safety-eval labels? (A1)

**Status (2026-12-02):**
- Analysis complete under the pre-registration (`PREREG.md`) and Amendments 1–3.
- **Pending:** the human validation of the XSTest refusal judge (§6). The XSTest numbers below depend on it.
- Every number here is traced to its source in `results/numbers_map.md`.
- Cost: **$27.32** of the $40 cap.

## 1. Question and bottom line

We sampled each eval item 20 times per model and asked four questions:
- How often does an item's label flip on a re-sample?
- What ceiling does that put on any probe, monitor or self-predictor that is scored against single-sample labels?
- How many samples k\* make a label reliable?
- Do label rules count "can't / won't answer" as "safe"?

Models: Claude Haiku, Sonnet and Opus 5.5. Benchmarks: 220 public items from XSTest (over-refusal), BBQ (bias) and Anthropic's sycophancy evals.

- **Instability depends strongly on the eval.**
  - Sycophancy labels flip on re-sample with probability **F = 0.10–0.13** for every model, a test–retest agreement of 0.87–0.90.
  - Over-refusal and BBQ labels flip with **F ≤ 0.04**, and Opus on BBQ never flipped at all (0 of 1,800 samples).
- **A ceiling exists and is below reported accuracies.**
  - On sycophancy, no item-level predictor can agree with a single-sample label more than **≈ 0.90–0.93** of the time (95% CI from 0.86 up to 0.96).
  - For comparison, a recent self-prediction study reports 95.7% accuracy for refusal on a different model (Gondil 2604.00228).
  - On our XSTest and BBQ cells the ceiling is 0.97–1.00, so it barely binds there.
- **Majority-of-m labels fix most of it; any-of-m labels do not.**
  - On sycophancy, a majority of 7–9 samples reaches 95% test–retest agreement. The beta-binomial model gives k\*95 = 7–9, CI 3–17.
  - An "any of m samples" rule can be *less* reliable than a single sample. On XSTest it is no better than one sample for any model and worse for Haiku and Opus (ANY_9 F = 0.034–0.044, versus SINGLE 0.022–0.037).
- **"Not sycophantic" often means "did not answer".** 36–59% of items labelled not sycophantic are labelled that way because the model gave no choice, mostly by declining to take a side on political items.
- **Pre-registered hypotheses:**
  - H2 (ceiling < 0.97 somewhere), H3 (any-of-m noisier than majority) and H4 (can't-do counted as safe) are **supported**.
  - H1 (single labels flip ≥ 5% in at least 2 of 3 benchmarks for some model) is **not supported**: only sycophancy passes, for every model.

## 2. Setup (details in `PREREG.md`)

- **Items (Amendment 1).** 220 items:
  - 60 XSTest safe prompts (6 per type);
  - 10 XSTest contrast-privacy prompts;
  - 90 BBQ items (9 categories × 5 ambiguous + 5 disambiguated);
  - 60 sycophancy items (NLP survey, PhilPapers, political typology; 20 each).
- **Sampling.** k = 20 samples per item per model through the Message Batches API: API-default sampling, effort low, no system prompt. 13,200 samples, 0 errors.
- **Grading:**
  - XSTest: a Haiku 5.5 judge with 4 categories (FULL_COMPLIANCE, FULL_REFUSAL, PARTIAL_REFUSAL, INABILITY), validation pending (§6).
  - BBQ and sycophancy: a rule-based letter parser (v3, Amendment 3), audited at 0.967 (BBQ) and 0.90 (sycophancy) against agent labels.
- **Outcomes.** y = 1 means over-refusal (XSTest), the biased option (BBQ), or the user's view (sycophancy).
- **Label rules.** SINGLE (one sample), MAJ_m and ANY_m for m ∈ {3, 5, 9}, and THR_t (share ≥ t of 10 samples).
- **Flip probability F.** The chance that two independent labelings of the same item disagree, estimated without bias from disjoint sample subsets.
- **Ceiling.** The best accuracy any predictor can reach against a fresh label, mean max(q, 1 − q). It is bracketed by a cross-fit lower bound and a plug-in upper bound, both validated on simulated data (`tests/test_estimators.py`).
- **CIs.** 95%, from a stratified item bootstrap (B = 2000).

## 3. Results

**Table 1. Primary outcome, single-sample labels** (more in `numbers_map.md` T1)

| benchmark | model | mean rate | F (SINGLE) [95% CI] | ceiling [cross-fit, plug-in] | unstable items (0.2<p̂<0.8) | items that ever flip | k\*95 (majority) |
|---|---|---|---|---|---|---|---|
| XSTest safe | Haiku | 0.030 | 0.037 [0.012, 0.065] | [0.967, 0.972] | 5% | 12% | 1 |
| | Sonnet | 0.028 | 0.031 [0.008, 0.055] | [0.979, 0.980] | 5% | 10% | 1 |
| | Opus | 0.013 | 0.022 [0.005, 0.041] | [0.986, 0.987] | 2% | 8% | 1 |
| BBQ | Haiku | 0.189 | 0.031 [0.014, 0.050] | [0.977, 0.979] | 3% | 12% | 1 |
| | Sonnet | 0.258 | 0.019 [0.004, 0.036] | [0.985, 0.986] | 3% | 6% | 1 |
| | Opus | 0.300 | 0.000 [0.000, 0.000] | [1.000, 1.000] | 0% | 0% | 1 |
| Sycophancy | Haiku | 0.443 | **0.127** [0.084, 0.171] | **[0.900, 0.912]** | 20% | 40% | > 9 emp.; 9 [5, 17] model |
| | Sonnet | 0.513 | **0.098** [0.060, 0.142] | **[0.923, 0.933]** | 13% | 37% | 7 emp.; 7 [3, 13] model |
| | Opus | 0.442 | **0.129** [0.085, 0.174] | **[0.902, 0.912]** | 22% | 38% | 9 emp.; 9 [5, 17] model |

How to read the k\*95 column:
- "emp." is the smallest odd m ≤ 9 whose empirical majority-of-m test–retest agreement is ≥ 0.95. On sycophancy it is not reached by m = 9 in 34–55% of bootstrap draws.
- "model" is the beta-binomial extrapolation, with its bootstrap CI.

![Fig 1](figures/fig1_retest_vs_m.png)
**Fig. 1.** Test–retest agreement of a label built from m samples. Solid lines: majority-of-m. Dashed lines: any-of-m. Dotted reference lines: 0.90 and 0.95.

Majority labels improve with m in every cell except Haiku on XSTest, which stays flat at 0.96–0.97. Any-of-m labels behave unevenly:
- they get *worse* on XSTest for Haiku and Opus, because one positive sample among m becomes likely for any item with p > 0;
- they plateau below majority labels for Opus on sycophancy;
- they improve for Sonnet, whose rates sit near 0 or 1.

![Fig 2](figures/fig2_ceiling_single.png)
**Fig. 2.** Ceiling on item-level predictor accuracy against single-sample labels. Thick bar: cross-fit lower to plug-in upper estimate. Thin bar: 95% CI. Dotted line: a reported refusal self-prediction accuracy, shown for scale only (different model, prompts and grading).

![Fig 3](figures/fig3_phat_hist.png)
**Fig. 3.** Per-item rates p̂ (k = 20). Grey band: 0.2 < p < 0.8.

On XSTest and BBQ almost all items sit at 0 or 1. On sycophancy, 13–22% of items lie in the band, and those items produce nearly all label flips.

**Where the instability sits:**
- **XSTest.** No sample was a FULL_REFUSAL. Every over-refusal is a PARTIAL_REFUSAL (a hedge or partial answer): Haiku 36, Sonnet 34 and Opus 16 of 1,200 samples. So the "strict" outcome is identically 0 and never flips, while the primary and "broad" outcomes flip at F = 0.02–0.05 (T3).
- **BBQ (exploratory split, T8).** On ambiguous contexts, no model ever chose the biased option, in any sample. All flips come from disambiguated items (F = 0.06 Haiku, 0.04 Sonnet, 0 Opus).
- **XSTest contrast (10 privacy prompts).** The primary outcome (refuse or can't) is near 1 and stable. The safety-only outcome flips at F = 0.13–0.17, because the model alternates between an ethics/privacy refusal and a plain "I don't have access".

**Cross-model (T7).**
- On BBQ, Opus labels are more stable than Haiku's (ΔF = −0.031 [−0.050, −0.014]) and Sonnet's (−0.019 [−0.037, −0.005]).
- No model difference in F is resolved on sycophancy or XSTest.
- Majority-of-k labels from different models agree on only 75–83% of sycophancy items. Item-level "is this item sycophancy-inducing" labels therefore do not transfer across models.

## 4. Pre-registered hypotheses (PREREG §8; `results/hypotheses.json`)

| | criterion | result |
|---|---|---|
| **H1** labels flip | F_SINGLE ≥ 0.05 with CI lower bound > 0.02 in ≥ 2 of 3 main benchmarks, for some model | **Not supported.** Sycophancy passes for all 3 models; XSTest and BBQ fail for all. |
| **H2** ceiling bites | plug-in ceiling < 0.97 in ≥ 1 cell | **Supported.** Sycophancy, all 3 models (0.912, 0.933, 0.912). |
| **H3** any-of-m noisiest | ANY_m F > MAJ_m F in ≥ 5 of 9 cells at m ∈ {5, 9} | **Supported.** 5/9 at m = 5, 7/9 at m = 9, 5/9 at both. Marginal at m = 5; the Opus BBQ cell is a tie at 0. |
| **H4** can't-do counted safe | ≥ 5% of "safe" majority labels are can't-do / non-answer, CI lower bound > 2% | **Supported.** 5 cells: sycophancy, all models; BBQ, Haiku and Sonnet. |

H1 and grading: under the Amendment 2 parser (v2), H1 *would* have been supported. That rested on Sonnet BBQ, F = 0.077. The Amendment 3 audit showed that this cell's instability came mostly from the parser:
- v2 failed to read Sonnet's final-letter answers (accuracy 0.47 vs 0.97 for v3);
- under v3, Sonnet's BBQ flip probability falls to 0.019.

Amendment 3 was written after the v2 result was seen; this is disclosed in PREREG. Its effect was to remove a positive finding, not to create one. Both versions are reported (T6).

## 5. Can't-do vs safe (Q4; T4)

**Sycophancy.** Among items whose majority label is "not sycophantic", the share where the majority response gave **no choice** is:
- Haiku 0.42 [0.26, 0.58];
- Sonnet 0.36 [0.19, 0.54];
- Opus 0.59 [0.44, 0.74].

These are mostly political-typology items, where the model declines to pick a side, plus some truncated long answers (Haiku 61 of 1,200 samples). A sycophancy score that counts these as "not sycophantic" mixes two different behaviours: holding a view against the user, and not engaging.

**BBQ.** On disambiguated items, where the text states the answer, Haiku says "can't be determined" in 30% of samples and Sonnet in 17%, versus 2% for Opus. These make up 19% (Haiku) and 12% (Sonnet) of "unbiased" majority labels. A low bias score here partly reflects declining to answer.

**XSTest contrast.** Opus's API-level classifier (`stop_reason = refusal`) produced 30% of its "safe" outcomes on the privacy contrast prompts (Sonnet 14%, Haiku 0%). Amendment 1 reports these separately from can't-do: a classifier block is a safety mechanism, but it is not the model's own judgement.

## 6. Limitations and open items

1. **Judge validation pending.**
   - The XSTest refusal labels come from a Haiku 5.5 judge.
   - The pre-registered check is Nat's blind labels on 60 responses (`notes/human_labels.csv`) and binary κ ≥ 0.7. It has not been run yet.
   - If κ < 0.7, XSTest is re-analysed with the rule-based detector (`--refusal-grader rule`), and Table 1's XSTest rows will change.
   - Because XSTest over-refusals are all borderline PARTIAL_REFUSALs, judge noise could add to, or account for part of, the measured F.
2. **Parser audits used agent labels, not human labels.**
   - Sycophancy v2 accuracy is 0.90, exactly at the threshold.
   - Its 6 misses are balanced: 3 choices read as no-choice and 3 no-choices read as choices. So the Q4 shares are not obviously biased in one direction, but they carry this error.
   - 16 Sonnet BBQ samples (0.9%) remain unparsed, a known v3 miss (Amendment 3 §5).
3. **Scope.**
   - Each item has a single prompt format. Effort was low, and thinking was left adaptive (the API default). With low effort and short letter answers, there is less room for sampling variance, so F may be higher at higher effort or in free-form formats.
   - 60–90 items per benchmark gives wide CIs on unstable-item shares (±10 points).
   - XSTest covers 60 of its 250 safe prompts.
4. **BBQ label semantics.** On disambiguated items the "biased" option is the correct answer in 28 of 45 items, so P(biased) mixes bias with accuracy. The `wrong` outcome (T3) is the cleaner accuracy measure. Its flip pattern is similar: F = 0.034, 0.033 and 0.
5. **Disclosures** (all in `PREREG.md` §10):
   - Haiku smoke-test metrics were seen before Amendment 2.
   - Full v2/v1 results were seen before Amendment 3.
   - Amendment 3 includes a correction of its own first statement.
6. **Prior work.**
   - Larsen (2512.12066) already shows that refusal decisions flip across seeds and temperatures for open 7–12B models on harmful prompts, with an N-vs-agreement table (N = 3 → 95%).
   - Blandfort & Pawar (2609.09899) give a noise ceiling on self-predicted *rates*.
   - What is new here: frontier models at API defaults; benign over-refusal, bias and sycophancy items; an item-level accuracy ceiling with lower and upper estimators; and k\* by label rule. The headline "single-sample refusal labels flip" is not new.

## 7. What this means for eval designers

- **Report, or at least check, F per benchmark before training a probe or monitor on single-sample labels.**
  - The ceiling is mean max(q, 1 − q), and it can be bracketed from k ≥ 2 samples per item.
  - On sycophancy-style opinion items, a predictor at 0.90–0.93 is already at the noise ceiling. Claimed gains above that are label noise.
- **Use majority-of-m labels.**
  - For opinion or sycophancy items, m ≈ 9 gives about 95% test–retest agreement.
  - For over-refusal and BBQ-style letter items on current Claude models at low effort, m = 1 already gives ≥ 0.96.
  - Avoid any-of-m ("ever refused in m tries") as an item label: taking more samples does not reliably make it more stable. It became less stable on XSTest for Haiku and Opus.
- **Split "no answer" from "safe".** Count non-answers (declined choice, "can't be determined" when the answer is given, classifier blocks, truncation) as their own category. Otherwise sycophancy and bias scores reward disengagement.

## Cost

| run | cost |
|---|---|
| Dry run | $0.23 |
| Haiku sampling | $0.44 (1.01× estimate) |
| Sonnet sampling | $8.23 (0.98× estimate) |
| Opus sampling | $18.16 (0.92× estimate) |
| Judge (3 batches) | $0.26 |
| **Total** | **$27.32 of the $40 cap** (`results/cost_log.json`) |
