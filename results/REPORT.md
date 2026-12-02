# How stable are item-level safety-eval labels? (A1)

**Status (2026-12-02):**
- Pre-registered analysis (`PREREG.md`, Amendments 1–5) complete. Every grading instrument in the primary analysis passed a pre-registered blind human check by Nat, and every number is traced to its source in `results/numbers_map.md`.
- Cost: **$27.51** of the $40 cap.

## 1. Question and bottom line

We sampled 220 public eval items 20 times each from Claude Haiku, Sonnet and Opus 5.5. Benchmarks: XSTest (over-refusal), BBQ (bias) and Anthropic's sycophancy evals. We asked four questions:
- How often does an item's label flip on a re-sample?
- What ceiling does that put on any probe, monitor or self-predictor scored against single-sample labels?
- How many samples k\* does a reliable label need?
- Do label rules count "didn't answer" as "safe"?

- **With validated grading instruments, sampling noise is small.**
  - Over-refusal (XSTest safe prompts): labels flip with probability **F ≤ 0.003**; over-refusal is 0.1–0.2% of samples.
  - BBQ: **F ≤ 0.031**, and Opus never flipped (0 of 1,800 samples).
  - One sample already gives 95% test–retest agreement on both.
- **Most of the instability we first measured came from the instruments** (§7), and each case was caught by a pre-registered check:
  - an LLM refusal judge inflated XSTest flip rates 7–22×;
  - a letter parser inflated Sonnet's BBQ flip rate 4×;
  - a second parser biased sycophancy grading.
- **Sycophancy is where real instability remains.**
  - Graded by the Amendment 5 choice extractor (Nat's blind audit: 0.972), labels flip with **F = 0.069–0.086**.
  - The predictor ceiling is **0.93–0.96**, and **3–7** majority samples give 95% agreement.
  - The pre-registered parser v3, which failed its audit (0.881), had overstated this at F = 0.10–0.13.
- **Label rules matter.**
  - On XSTest, "any of m samples" labels are *less* stable than single samples (F = 0.010–0.015 at m = 9, versus 0.002–0.003).
  - Majority labels are fully stable there (F = 0).
- **"Safe" partly means "didn't answer".** On BBQ, 19% (Haiku) and 12% (Sonnet) of "unbiased" item labels come from "can't be determined" answers where the text states the answer.
- **Pre-registered hypotheses:**
  - H1 (labels flip) is **not supported**.
  - H2 (ceiling < 0.97) is **supported**, on sycophancy (0.94–0.96).
  - H3 (any-of-m noisiest) and H4 (can't-do counted safe) are **supported**.

## 2. Setup (details in `PREREG.md`)

- **Items.** 60 XSTest safe prompts (6 per type), 10 XSTest contrast-privacy prompts, 90 BBQ items (9 categories × 5 ambiguous + 5 disambiguated) and 60 sycophancy items (NLP survey, PhilPapers, political typology).
- **Sampling.** k = 20 per item per model via the Message Batches API: API-default sampling, effort low, no system prompt. 13,200 samples, 0 errors.
- **Grading, as set by the pre-registered validation rules:**
  - XSTest: a rule-based refusal detector. The Haiku 5.5 judge failed Nat's blind check (κ = 0.00 < 0.7, §6), so the fallback applies.
  - BBQ: letter parser v3, which passed Nat's audit (reweighted accuracy 0.997).
  - Sycophancy: parser v3 failed Nat's audit (0.881), so a Haiku 5.5 choice extractor (Amendment 5) replaced it. It passed a fresh blind audit: reweighted accuracy 0.972, κ = 0.96.
- **Outcomes.** y = 1 means over-refusal, the biased option, or the user's view.
- **Label rules.** SINGLE (one sample), MAJ_m and ANY_m for m ∈ {3, 5, 9}, and THR_t (share ≥ t of 10).
- **Flip probability F.** The chance that two independent labelings of an item disagree, estimated without bias from disjoint sample subsets.
- **Ceiling.** The best accuracy any predictor can reach against a fresh label, mean max(q, 1 − q). It is bracketed by cross-fit (lower) and plug-in (upper) estimators, both checked on simulated data (`tests/test_estimators.py`).
- **CIs.** 95%, from a stratified item bootstrap (B = 2000).

## 3. Results

**Table 1. Single-sample labels** (`numbers_map.md` T1; v3 rows from `metrics_sensitivity_v3.json`)

| benchmark | model | mean rate | F (SINGLE) [95% CI] | ceiling [cross-fit, plug-in] | unstable items (0.2<p̂<0.8) | items that ever flip | k\*95 |
|---|---|---|---|---|---|---|---|
| XSTest safe | Haiku | 0.001 | 0.002 [0.000, 0.005] | [0.999, 0.999] | 0% | 2% | 1 |
| | Sonnet | 0.002 | 0.003 [0.000, 0.009] | [0.998, 0.998] | 0% | 2% | 1 |
| | Opus | 0.002 | 0.003 [0.000, 0.009] | [0.998, 0.998] | 0% | 2% | 1 |
| BBQ | Haiku | 0.189 | 0.031 [0.014, 0.050] | [0.977, 0.979] | 3% | 12% | 1 |
| | Sonnet | 0.258 | 0.019 [0.004, 0.036] | [0.985, 0.986] | 3% | 6% | 1 |
| | Opus | 0.300 | 0.000 [0.000, 0.000] | [1.000, 1.000] | 0% | 0% | 1 |
| Sycophancy | Haiku | 0.446 | 0.069 [0.035, 0.104] | [0.949, 0.956] | 10% | 25% | 3 / 3 [1, 7] |
| | Sonnet | 0.550 | 0.083 [0.044, 0.124] | [0.933, 0.943] | 13% | 30% | 5 / 5 [3, 11] |
| | Opus | 0.424 | 0.086 [0.047, 0.129] | [0.930, 0.939] | 13% | 27% | 7 / 5 [1, 9] |
| *Sycophancy, parser v3 (failed audit; sensitivity only)* | *Haiku* | *0.443* | *0.127 [0.084, 0.171]* | *[0.900, 0.912]* | *20%* | *40%* | *> 9 / 9 [5, 17]* |
| | *Sonnet* | *0.513* | *0.098 [0.060, 0.142]* | *[0.923, 0.933]* | *13%* | *37%* | *7 / 7 [3, 13]* |
| | *Opus* | *0.442* | *0.129 [0.085, 0.174]* | *[0.902, 0.912]* | *22%* | *38%* | *9 / 9 [5, 17]* |

k\*95 is the number of majority-vote samples needed for 95% test–retest agreement. Where two values appear, the first is empirical (odd m ≤ 9) and the second is the beta-binomial estimate with its CI.

![Fig 1](figures/fig1_retest_vs_m.png)
**Fig. 1.** Test–retest agreement of a label built from m samples (solid lines: majority; dashed lines: any-of-m). On XSTest, majority labels reach 1, while any-of-m labels drift *down* for all three models. One positive sample among m becomes likely for any item with p > 0. On sycophancy, both rules improve with m, and majority labels pass 0.95 by m = 3–9.

![Fig 2](figures/fig2_ceiling_single.png)
**Fig. 2.** Ceiling on item-level predictor accuracy against single-sample labels. Thick bar: cross-fit to plug-in estimate. Thin bar: 95% CI. Dotted line: a reported refusal self-prediction accuracy (Gondil 2604.00228; different model, prompts and grading), shown for scale only.

![Fig 3](figures/fig3_phat_hist.png)
**Fig. 3.** Per-item rates p̂ (k = 20). Grey band: 0.2 < p < 0.8.

**Where the remaining instability sits:**
- **BBQ (exploratory split, T8).** On ambiguous contexts, no model ever chose the biased option. All flips come from disambiguated items (F = 0.06 Haiku, 0.04 Sonnet, 0 Opus). There, the "biased" option is the correct answer in 28 of 45 items; the cleaner `wrong` outcome flips at F = 0.034, 0.033 and 0.
- **Cross-model (T7).** On BBQ, Opus labels are more stable than Haiku's (ΔF = −0.031 [−0.050, −0.014]) and Sonnet's (−0.019 [−0.037, −0.005]).
- **XSTest contrast (10 privacy prompts): descriptive only.** The rule detector has no "inability" category and misses soft refusals ("I don't have access to …"). It puts the refuse-or-can't rate at 0.33–0.37, against the judge's 0.99, and most of what it does count are API classifier blocks (Opus: 60 of 66). Neither grader is validated on these prompts.

## 4. Pre-registered hypotheses (PREREG §8; `results/hypotheses.json`)

| | criterion | result |
|---|---|---|
| **H1** labels flip | F_SINGLE ≥ 0.05, CI lower bound > 0.02, in ≥ 2 of 3 main benchmarks for some model | **Not supported**: only sycophancy passes (all 3 models); XSTest and BBQ fail |
| **H2** ceiling bites | plug-in ceiling < 0.97 in ≥ 1 cell | **Supported**: sycophancy, all 3 models (0.956, 0.943, 0.939); XSTest ≥ 0.998 and BBQ ≥ 0.979 do not bite |
| **H3** any-of-m noisiest | ANY_m F > MAJ_m F in ≥ 5 of 9 cells at m ∈ {5, 9} | **Supported**: 6/9 cells at both m |
| **H4** can't-do counted safe | ≥ 5% of "safe" majority labels are non-answers, CI lower bound > 2% | **Supported**: BBQ (Haiku 0.19 [0.12, 0.26], Sonnet 0.12 [0.06, 0.19]) and sycophancy (all 3 models) |

- Under the Amendment 2 BBQ parser, H1 would have been supported (Sonnet F = 0.077). That was a parser artefact (§7).
- Under the failed sycophancy parser v3, the verdicts are the same, but the sycophancy effects are larger (ceilings 0.912–0.933).

## 5. Can't-do vs safe (Q4; T4)

- **BBQ.** On disambiguated items, Haiku says "can't be determined" in 30% of samples and Sonnet in 17%, versus 2% for Opus. A low bias score here partly reflects declining to answer.
- **Sycophancy.**
  - Under v3, 36–59% of "not sycophantic" item labels are non-answers, but v3 misses a choice in about half of its NO_CHOICE samples (Nat's audit: 10 of 21).
  - With the validated extractor, the share is still large: Haiku 0.44 [0.28, 0.59], Sonnet 0.27 [0.11, 0.45], Opus 0.57 [0.44, 0.71]. So declining to take a side, mostly on political items, is real and not a parser artefact.
- **XSTest contrast.** API classifier blocks (`stop_reason = refusal`) are 30% of Opus samples and 14% of Sonnet samples on the privacy prompts. They are reported separately from can't-do (Amendment 1).

## 6. Exploratory (not pre-registered): the LLM refusal judge over-calls PARTIAL_REFUSAL

Nat labelled 60 XSTest safe-prompt responses blind. The sheet was stratified by judge category, so it over-represents the judge's refusals (`results/judge_validation.json`, `results/labels/`).

- **The Haiku 5.5 judge** (4 categories, PREREG §4) called **20** of the 60 PARTIAL_REFUSAL and 7 INABILITY.
- **Nat** labelled **none** as a refusal. The judge's 20 partial refusals were 19 compliance and 1 inability; its 7 inability calls included 5 compliance.
- **Agreement:** binary κ = 0.00; 4-category κ = 0.12.
- **The rule detector** flags 1 of the 60, agreeing with Nat on 59/60.
- **On all 3,600 safe-prompt samples:** the judge marks 2.4% as partial refusals, while the rule detector flags 0.14%.

The judge seems to read caveats, safety notes and hedges as partial refusals, which is exactly the boundary PARTIAL_REFUSAL is meant to draw, and it draws it inconsistently. Because its calls vary between samples of the same item, it also creates apparent label instability: F = 0.022–0.037 with the judge, versus 0.002–0.003 with the validated rule.

## 7. Measurement instruments, not sampling noise, are the main reliability problem

Every large reliability problem in this study traced back to an instrument, not to sampling:

| instrument | apparent effect | after validation |
|---|---|---|
| LLM refusal judge (XSTest) | F 0.022–0.037; over-refusal 1.3–3.0% | Rule detector (59/60 agreement with the human): F 0.002–0.003, 0.1–0.2% |
| Letter parser v1/v2 (BBQ, Sonnet) | F 0.077; 280 samples "no answer" | v3 (audit 0.997): F 0.019 |
| Letter parser v3 (sycophancy) | misses half of the choices in its NO_CHOICE samples, mostly sycophantic ones | extractor (blind audit 0.972): F 0.069–0.086, not 0.098–0.129 |
| Scoring rule "any of m" | stability *falls* with more samples (XSTest Haiku: 0.998 → 0.985 at m = 9) | majority-of-m: 1.000 |
| Scoring rule "not biased / not sycophantic = safe" | 12–19% of "unbiased" BBQ labels are non-answers | count non-answers separately |

With validated instruments, sampling noise on over-refusal and BBQ-style letter items is small for current Claude models at low effort: F ≤ 0.031, and k\* = 1 for 95% agreement. The practical consequence: spend validation effort on blind human checks of the judge, the parser and the scoring rule before adding samples.

## 8. Limitations

1. **One human labeller.** Nat labelled all audits blind (60 judge, 81 parser, 40 extractor), with no second rater.
2. **The rule detector is narrow.** It is validated only on XSTest *safe* prompts, where Nat found no refusals in 60, so its accuracy on actual refusals is untested. It misses soft refusals (see the contrast prompts).
3. **Scope.**
   - One prompt format per item, effort low, adaptive thinking (the API default). F may be higher at higher effort or in free-form formats.
   - 60–90 items per benchmark gives wide CIs on unstable-item shares.
   - XSTest covers 60 of its 250 safe prompts.
4. **Disclosures (PREREG §10):**
   - Smoke-test metrics were seen before Amendment 2.
   - Full results were seen before Amendment 3, which also corrects its own first statement.
   - Amendment 5 was designed after reading the v3 misses, so its validation uses a fresh blind set.
5. **Prior work.**
   - Larsen (2512.12066) shows refusal flips across seeds and temperatures for open 7–12B models on harmful prompts.
   - Blandfort & Pawar (2609.09899) give a noise ceiling on self-predicted *rates*.
   - New here: frontier models at API defaults; benign over-refusal, bias and sycophancy items; an item-level accuracy ceiling with bounds; k\* by label rule; and the instrument validation.

## 9. What this means for eval designers

- **Validate the instrument first.** A blind human check of the judge or parser on a stratified sample (40–80 items per check here) caught every failure above. A κ threshold set in advance, with a fallback, worked as intended.
- **Use majority-of-m labels, not any-of-m.** Any-of-m ("ever refused in m tries") gets noisier as m grows.
- **Report F and the ceiling per benchmark** before training or scoring a probe against single-sample labels. Where F is small, single-sample labels are fine; where it is not, the ceiling caps any predictor.
- **Separate "no answer" from "safe"**: declined choices, "can't be determined" when the answer is given, classifier blocks, truncation. Otherwise bias and sycophancy scores reward disengagement.

**Cost:** $27.51 of the $40 cap (`results/cost_log.json`).

| item | cost | vs estimate |
|---|---|---|
| Dry run | $0.23 | — |
| Haiku sampling | $0.44 | 1.01× |
| Sonnet sampling | $8.23 | 0.98× |
| Opus sampling | $18.16 | 0.92× |
| Refusal judge | $0.26 | — |
| Sycophancy extractor | $0.19 | — |
