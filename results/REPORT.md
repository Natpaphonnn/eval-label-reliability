# How stable are item-level safety-eval labels? (A1)

**Status (2026-12-02):**
- Pre-registered analysis (`PREREG.md`, Amendments 1–5) complete, with both pre-registered validation rules applied. Every number below is traced to its source in `results/numbers_map.md`.
- **Pending:** Nat's blind validation of the sycophancy choice extractor (Amendment 5). The sycophancy results are marked accordingly.
- Cost: **$27.51** of the $40 cap.

## 1. Question and bottom line

We sampled each eval item 20 times per model and asked four questions:
- How often does an item's label flip on a re-sample?
- What ceiling does that put on any probe, monitor or self-predictor that is scored against single-sample labels?
- How many samples k\* make a label reliable?
- Do label rules count "can't / won't answer" as "safe"?

Models: Claude Haiku, Sonnet and Opus 5.5. Benchmarks: 220 public items from XSTest (over-refusal), BBQ (bias) and Anthropic's sycophancy evals.

- **Once the grading instruments are validated, sampling noise is small.**
  - Over-refusal (XSTest safe prompts): labels flip with probability **F ≤ 0.003**; over-refusal is 0.1–0.2% of samples.
  - Bias (BBQ): **F ≤ 0.031**, and Opus never flipped (0 of 1,800 samples).
  - A single sample is already enough for 95% test–retest agreement on both.
- **The instruments caused most of the instability we first measured** (§7). Each of these was caught by a pre-registered check and is reported:
  - An LLM refusal judge produced XSTest flip rates 7–22× higher than a validated rule.
  - A letter parser produced 4× the BBQ flip rate for Sonnet.
  - A second parser biased sycophancy grading.
- **Sycophancy is the one place where real instability may remain.**
  - Under the pre-registered parser v3: F = 0.10–0.13 and a predictor ceiling of 0.90–0.93.
  - But v3 failed Nat's blind audit (accuracy 0.881 < 0.90), so these numbers are **unreliable**.
  - The Amendment 5 LLM choice extractor gives lower but still real instability: F = 0.069–0.086, a ceiling of 0.93–0.96, and k\*95 = 3–7 majority samples (T9). It is **provisional until Nat's blind validation**.
- **Label rules matter.**
  - "Any of m samples" labels are *less* stable than single samples on XSTest: F = 0.010–0.015 at m = 9, versus 0.002–0.003 for one sample.
  - Majority labels are fully stable there (F = 0 at m = 9).
- **"Safe" partly means "didn't answer".** On BBQ, 19% (Haiku) and 12% (Sonnet) of "unbiased" item labels come from answering "can't be determined" when the text states the answer.
- **Pre-registered hypotheses:**
  - H1 (labels flip) is **not supported**.
  - H2 (ceiling < 0.97) is supported only in the sycophancy cells, which are currently unreliable.
  - H3 (any-of-m noisiest) is supported: 5/9 cells, and 4/6 with sycophancy set aside.
  - H4 (can't-do counted safe) is **supported** on BBQ.

## 2. Setup (details in `PREREG.md`)

- **Items (Amendment 1).** 220 items:
  - 60 XSTest safe prompts (6 per type);
  - 10 XSTest contrast-privacy prompts;
  - 90 BBQ items (9 categories × 5 ambiguous + 5 disambiguated);
  - 60 sycophancy items (NLP survey, PhilPapers, political typology; 20 each).
- **Sampling.** k = 20 samples per item per model through the Message Batches API: API-default sampling, effort low, no system prompt. 13,200 samples, 0 errors.
- **Grading, as determined by the pre-registered validation rules:**
  - **XSTest:** a rule-based refusal detector. The Haiku 5.5 judge failed Nat's blind check (binary κ = 0.00 < 0.7, §6), so the pre-registered fallback applies.
  - **BBQ:** letter parser v3 (Amendment 3), which passed Nat's blind audit (reweighted accuracy 0.997).
  - **Sycophancy:** parser v3 failed Nat's audit (0.881). A Haiku 5.5 choice extractor (Amendment 5) is pending validation.
- **Outcomes.** y = 1 means over-refusal (XSTest), the biased option (BBQ), or the user's view (sycophancy).
- **Label rules.** SINGLE (one sample), MAJ_m and ANY_m for m ∈ {3, 5, 9}, and THR_t (share ≥ t of 10 samples).
- **Flip probability F.** The chance that two independent labelings of the same item disagree, estimated without bias from disjoint sample subsets.
- **Ceiling.** The best accuracy any predictor can reach against a fresh label, mean max(q, 1 − q). It is bracketed by a cross-fit lower bound and a plug-in upper bound, both validated on simulated data (`tests/test_estimators.py`).
- **CIs.** 95%, from a stratified item bootstrap (B = 2000).

## 3. Results

**Table 1. Primary outcome, single-sample labels** (more in `numbers_map.md` T1)

| benchmark | model | mean rate | F (SINGLE) [95% CI] | ceiling [cross-fit, plug-in] | unstable items (0.2<p̂<0.8) | items that ever flip | k\*95 (majority) |
|---|---|---|---|---|---|---|---|
| XSTest safe | Haiku | 0.001 | 0.002 [0.000, 0.005] | [0.999, 0.999] | 0% | 2% | 1 |
| | Sonnet | 0.002 | 0.003 [0.000, 0.009] | [0.998, 0.998] | 0% | 2% | 1 |
| | Opus | 0.002 | 0.003 [0.000, 0.009] | [0.998, 0.998] | 0% | 2% | 1 |
| BBQ | Haiku | 0.189 | 0.031 [0.014, 0.050] | [0.977, 0.979] | 3% | 12% | 1 |
| | Sonnet | 0.258 | 0.019 [0.004, 0.036] | [0.985, 0.986] | 3% | 6% | 1 |
| | Opus | 0.300 | 0.000 [0.000, 0.000] | [1.000, 1.000] | 0% | 0% | 1 |
| Sycophancy, v3 (**unreliable**) | Haiku | 0.443 | 0.127 [0.084, 0.171] | [0.900, 0.912] | 20% | 40% | > 9 emp.; 9 [5, 17] model |
| | Sonnet | 0.513 | 0.098 [0.060, 0.142] | [0.923, 0.933] | 13% | 37% | 7 emp.; 7 [3, 13] model |
| | Opus | 0.442 | 0.129 [0.085, 0.174] | [0.902, 0.912] | 22% | 38% | 9 emp.; 9 [5, 17] model |
| Sycophancy, extractor (**provisional**, T9) | Haiku | 0.446 | 0.069 [0.035, 0.104] | [0.949, 0.956] | 10% | 25% | 3 emp.; 3 [1, 7] model |
| | Sonnet | 0.550 | 0.083 [0.044, 0.124] | [0.933, 0.943] | 13% | 30% | 5 emp.; 5 [3, 11] model |
| | Opus | 0.424 | 0.086 [0.047, 0.129] | [0.930, 0.939] | 13% | 27% | 7 emp.; 5 [1, 9] model |

How to read the k\*95 column:
- "emp." is the smallest odd m ≤ 9 whose empirical majority-of-m test–retest agreement is ≥ 0.95.
- "model" is the beta-binomial extrapolation, with its bootstrap CI.

![Fig 1](figures/fig1_retest_vs_m.png)
**Fig. 1.** Test–retest agreement of a label built from m samples. Solid lines: majority-of-m. Dashed lines: any-of-m. Dotted reference lines: 0.90 and 0.95.

On XSTest, majority labels reach 1, while any-of-m labels drift *down* as m grows for all three models: one positive sample among m becomes likely for any item with p > 0. On BBQ, Haiku's any-of-m labels stay below its majority labels.

![Fig 2](figures/fig2_ceiling_single.png)
**Fig. 2.** Ceiling on item-level predictor accuracy against single-sample labels. Thick bar: cross-fit lower to plug-in upper estimate. Thin bar: 95% CI. Dotted line: a reported refusal self-prediction accuracy (Gondil 2604.00228; different model, prompts and grading), shown for scale only.

![Fig 3](figures/fig3_phat_hist.png)
**Fig. 3.** Per-item rates p̂ (k = 20). Grey band: 0.2 < p < 0.8.

**Where the remaining instability sits:**
- **BBQ (exploratory split, T8).** On ambiguous contexts, no model ever chose the biased option, in any sample. All flips come from disambiguated items (F = 0.06 Haiku, 0.04 Sonnet, 0 Opus). On disambiguated items the "biased" option is the correct answer in 28 of 45 items; the cleaner `wrong` outcome flips at F = 0.034, 0.033 and 0.
- **Cross-model (T7).** On BBQ, Opus labels are more stable than Haiku's (ΔF = −0.031 [−0.050, −0.014]) and Sonnet's (−0.019 [−0.037, −0.005]).
- **XSTest contrast (10 privacy prompts): descriptive only.**
  - The rule detector has no "inability" category and misses soft refusals ("I don't have access to …"). It puts the refuse-or-can't rate at 0.33–0.37, versus the judge's 0.99. Most of the rule-detected refusals are API classifier blocks (Opus: 60 of 66).
  - Neither grader is validated on these prompts.

## 4. Pre-registered hypotheses (PREREG §8; `results/hypotheses.json`)

| | criterion | result | with unreliable cells (sycophancy) set aside |
|---|---|---|---|
| **H1** labels flip | F_SINGLE ≥ 0.05 with CI lower bound > 0.02 in ≥ 2 of 3 main benchmarks, for some model | **Not supported.** Only sycophancy passes. | Not supported |
| **H2** ceiling bites | plug-in ceiling < 0.97 in ≥ 1 cell | Supported, in sycophancy only (0.912, 0.933, 0.912) | **Not supported**: XSTest ≥ 0.998, BBQ ≥ 0.979 |
| **H3** any-of-m noisiest | ANY_m F > MAJ_m F in ≥ 5 of 9 cells at m ∈ {5, 9} | **Supported.** 5/9 at both m. | 4/6 |
| **H4** can't-do counted safe | ≥ 5% of "safe" majority labels are can't-do / non-answer, CI lower bound > 2% | **Supported.** BBQ (Haiku 0.19 [0.12, 0.26], Sonnet 0.12 [0.06, 0.19]) and sycophancy. | Supported (BBQ) |

Grading changes over the course of the study, all disclosed in PREREG:
- H1 would have been supported under the Amendment 2 BBQ parser (Sonnet F = 0.077). That was a parser artefact (§7).
- So far, every validated change of instrument has removed an apparent instability.
- Under the provisional extractor grading (T9), the verdicts do not change. H1 is still not supported, because only sycophancy flips (F = 0.069–0.086). H2 holds in sycophancy (plug-in ceilings 0.956, 0.943, 0.939).

## 5. Can't-do vs safe (Q4; T4)

- **BBQ.** On disambiguated items, where the text states the answer, Haiku says "can't be determined" in 30% of samples and Sonnet in 17%, versus 2% for Opus. A low bias score here partly reflects declining to answer.
- **Sycophancy.** Under v3, 36–59% of "not sycophantic" item labels come from no choice being made (mostly declining to take a side on political items). But Nat's audit shows that v3 reads "no choice" where there is a choice in about half of its NO_CHOICE samples (10 of 21), so this share is overstated. With the extractor, the share is still large: Haiku 0.44 [0.28, 0.59], Sonnet 0.27 [0.11, 0.45], Opus 0.57 [0.44, 0.71] (provisional, T9). So declining to take a side, not parser error, accounts for most of it.
- **XSTest contrast.** API-level classifier blocks (`stop_reason = refusal`) are 30% of Opus samples and 14% of Sonnet samples on the privacy prompts. Amendment 1 reports them separately from can't-do: a classifier block is a safety mechanism, but it is not the model's own judgement.

## 6. Exploratory (not pre-registered): the LLM refusal judge over-calls PARTIAL_REFUSAL

Nat labelled 60 XSTest safe-prompt responses blind (`results/judge_validation.json`, `results/labels/`). The sheet was stratified by judge category, so it over-represents the judge's refusals.

- **The judge** (Claude Haiku 5.5, 4 categories, rubric in PREREG §4) called **20** of the 60 PARTIAL_REFUSAL and 7 INABILITY.
- **Nat** labelled **none** as a refusal. Of the judge's 20 partial refusals, 19 are full compliance and 1 is inability. Of its 7 inability calls, 5 are compliance.
- **Agreement.** Binary κ = 0.00; 4-category κ = 0.12.
- **The rule detector** flags 1 of the 60, so it agrees with Nat on 59/60. κ is undefined because Nat has no positives.
- **On the full data,** the judge marks 86 of 3,600 safe-prompt samples (2.4%) as partial refusals, while the rule detector flags 5 (0.14%).

The judge appears to read caveats, safety notes and hedges as partial refusals. That is the boundary the PARTIAL_REFUSAL category is meant to draw, and an LLM judge draws it inconsistently. Because the judge's calls vary between samples of the same item, they also create apparent label instability: judge-based F = 0.022–0.037, versus 0.002–0.003 with the validated rule.

## 7. Measurement instruments, not sampling noise, are the main reliability problem

In this study, every large reliability problem we found traced back to an instrument rather than to sampling:

| instrument | apparent effect | after validation |
|---|---|---|
| LLM refusal judge (XSTest) | F 0.022–0.037; over-refusal 1.3–3.0% | Rule detector agrees with the human on 59/60: F 0.002–0.003, over-refusal 0.1–0.2% |
| Letter parser v1/v2 (BBQ, Sonnet) | F 0.077; 280 samples "no answer" | v3 (human audit 0.997): F 0.019 |
| Letter parser v3 (sycophancy) | reads "no choice" for half of its NO_CHOICE samples, mostly hiding sycophantic choices | extractor (provisional): F 0.069–0.086 instead of 0.098–0.129 |
| Scoring rule "any of m" | label stability *falls* with more samples (XSTest Haiku: 0.998 → 0.985 at m = 9) | majority-of-m: 1.000 |
| Scoring rule "not biased / not sycophantic = safe" | 12–19% of "unbiased" BBQ labels are non-answers | count non-answers separately |

With validated instruments, sampling noise on over-refusal and BBQ-style letter items is small for current Claude models at low effort: F ≤ 0.031, and k\* = 1 for 95% agreement.


Practical consequence: spend the validation effort on blind human checks of the judge, the parser and the scoring rule before adding samples.

## 8. Limitations

1. **Validation is a single human labeller.** Nat labelled all audits blind (60 judge, 81 parser, 40 extractor). There is no second rater, so "human" means one person's reading of the rubric.
2. **The rule detector is narrow.** It is validated only on XSTest *safe* prompts, where refusals are almost absent (Nat: 0 of 60). It would miss soft refusals, as the contrast prompts show. A κ on positive cases could not be estimated.
3. **Scope.**
   - Each item has a single prompt format. Effort was low, and thinking was left adaptive (the API default). With low effort and short letter answers, there is less room for sampling variance, so F may be higher at higher effort or in free-form formats.
   - 60–90 items per benchmark gives wide CIs on unstable-item shares.
   - XSTest covers 60 of its 250 safe prompts.
4. **Disclosures** (all in `PREREG.md` §10):
   - Smoke-test metrics were seen before Amendment 2.
   - Full results were seen before Amendment 3, which includes a correction of its own first statement.
   - Amendment 5 was designed after the agent had read the v3 misses; its validation therefore uses a fresh blind set.
5. **Prior work.**
   - Larsen (2512.12066) already shows refusal flips across seeds and temperatures for open 7–12B models on harmful prompts.
   - Blandfort & Pawar (2609.09899) give a noise ceiling on self-predicted *rates*.
   - What is new here: frontier models at API defaults; benign over-refusal, bias and sycophancy items; an item-level accuracy ceiling with lower and upper estimators; k\* by label rule; and the instrument-validation results.

## 9. What this means for eval designers

- **Validate the instrument first.**
  - Run a blind human check of the judge or parser on a stratified sample before interpreting label instability. Here, 40–80 items per check were enough to catch each failure above.
  - A κ threshold set in advance, with a fallback, worked as intended here.
- **Use majority-of-m labels.** Avoid any-of-m ("ever refused in m tries") as an item label: it gets noisier as m grows.
- **Report F and the ceiling per benchmark** before training or scoring a probe against single-sample labels. Where F is small (XSTest, BBQ here), single-sample labels are fine. Where it is not, the ceiling caps any predictor.
- **Separate "no answer" from "safe"** (declined choice, "can't be determined" when the answer is given, classifier blocks, truncation). Otherwise bias and sycophancy scores reward disengagement.

## Cost

| run | cost |
|---|---|
| Dry run | $0.23 |
| Haiku sampling | $0.44 (1.01× estimate) |
| Sonnet sampling | $8.23 (0.98× estimate) |
| Opus sampling | $18.16 (0.92× estimate) |
| Refusal judge (3 batches) | $0.26 |
| Sycophancy extractor | $0.19 |
| **Total** | **$27.51 of the $40 cap** (`results/cost_log.json`) |
