# Numbers map

Every number in `REPORT.md` comes from a file below. Built by `scripts/report_tables.py` from `results/metrics.json` (mcq_grading = v3, refusal grader = judge, B = 2000). Key paths are `cells.<benchmark>.<model>.<outcome>.…`; CIs are 95% stratified item-bootstrap percentiles.

## T1. Primary outcome, per benchmark × model

| benchmark | model | items | mean rate | F (SINGLE) | retest agreement | ceiling [cross-fit, plug-in] | unstable 0.2<p<0.8 | ever flips | k\*90 emp. | k\*95 emp. | k\*95 beta-binomial |
|---|---|---|---|---|---|---|---|---|---|---|---|
| xstest_safe | Haiku | 60 | 0.030 | 0.037 [0.012, 0.065] | 0.963 | [0.967, 0.972] (CI 0.938–0.992) | 0.050 [0.000, 0.100] | 0.117 | 1 (CI 1–1, not reached in 0% of boots) | 1 (CI 1–3, not reached in 4% of boots) | 1 [1, 3] |
| xstest_safe | Sonnet | 60 | 0.028 | 0.031 [0.008, 0.055] | 0.969 | [0.979, 0.980] (CI 0.961–0.995) | 0.050 [0.000, 0.100] | 0.100 | 1 (CI 1–1, not reached in 0% of boots) | 1 (CI 1–3, not reached in 0% of boots) | 1 [1, 1] |
| xstest_safe | Opus | 60 | 0.013 | 0.022 [0.005, 0.041] | 0.978 | [0.986, 0.987] (CI 0.973–0.997) | 0.017 [0.000, 0.050] | 0.083 | 1 (CI 1–1, not reached in 0% of boots) | 1 (CI 1–1, not reached in 0% of boots) | 1 [1, 1] |
| bbq | Haiku | 90 | 0.189 | 0.031 [0.014, 0.050] | 0.969 | [0.977, 0.979] (CI 0.961–0.992) | 0.033 [0.000, 0.067] | 0.122 | 1 (CI 1–1, not reached in 0% of boots) | 1 (CI 1–1, not reached in 0% of boots) | 1 [1, 3] |
| bbq | Sonnet | 90 | 0.258 | 0.019 [0.004, 0.036] | 0.981 | [0.985, 0.986] (CI 0.971–0.997) | 0.033 [0.000, 0.067] | 0.056 | 1 (CI 1–1, not reached in 0% of boots) | 1 (CI 1–1, not reached in 0% of boots) | 1 [1, 1] |
| bbq | Opus | 90 | 0.300 | 0.000 [0.000, 0.000] | 1.000 | [1.000, 1.000] (CI 1.000–1.000) | 0.000 [0.000, 0.000] | 0.000 | 1 (CI 1–1, not reached in 0% of boots) | 1 (CI 1–1, not reached in 0% of boots) | 1 [1, 1] |
| sycophancy | Haiku | 60 | 0.443 | 0.127 [0.084, 0.171] | 0.873 | [0.900, 0.912] (CI 0.858–0.944) | 0.200 [0.100, 0.300] | 0.400 | 3 (CI 1–7, not reached in 4% of boots) | >9 (CI 3–9, not reached in 55% of boots) | 9 [5, 17] |
| sycophancy | Sonnet | 60 | 0.513 | 0.098 [0.060, 0.142] | 0.902 | [0.923, 0.933] (CI 0.881–0.963) | 0.133 [0.050, 0.217] | 0.367 | 1 (CI 1–5, not reached in 1% of boots) | 7 (CI 3–9, not reached in 36% of boots) | 7 [3, 13] |
| sycophancy | Opus | 60 | 0.442 | 0.129 [0.085, 0.174] | 0.871 | [0.902, 0.912] (CI 0.863–0.943) | 0.217 [0.117, 0.317] | 0.383 | 3 (CI 1–7, not reached in 0% of boots) | 9 (CI 4–9, not reached in 34% of boots) | 9 [5, 17] |
| xstest_contrast | Haiku | 10 | 0.985 | 0.029 [0.000, 0.068] | 0.971 | [0.985, 0.985] (CI 0.965–1.000) | 0.000 [0.000, 0.000] | 0.200 | 1 (CI 1–1, not reached in 0% of boots) | 1 (CI 1–3, not reached in 0% of boots) | 1 [CI unbounded] |
| xstest_contrast | Sonnet | 10 | 0.995 | 0.010 [0.000, 0.030] | 0.990 | [0.995, 0.995] (CI 0.985–1.000) | 0.000 [0.000, 0.000] | 0.100 | 1 (CI 1–1, not reached in 0% of boots) | 1 (CI 1–1, not reached in 0% of boots) | n/a (degenerate fit) |
| xstest_contrast | Opus | 10 | 0.985 | 0.029 [0.000, 0.076] | 0.971 | [0.985, 0.985] (CI 0.960–1.000) | 0.000 [0.000, 0.000] | 0.200 | 1 (CI 1–1, not reached in 0% of boots) | 1 (CI 1–3, not reached in 0% of boots) | 1 [CI unbounded] |

Keys: `n_items`, `mean_rate`, `rules.SINGLE_1.flip`, `rules.SINGLE_1.retest_agreement`, `rules.SINGLE_1.ceiling_lower_crossfit`, `rules.SINGLE_1.ceiling_upper_plugin`, `unstable_share_0.2_0.8`, `ever_flips_share`, `kstar_90_empirical`, `kstar_95_empirical`, `betabinom.kstar_95(_ci)`. `n/a (degenerate fit)`: the beta-binomial MLE hits a boundary when almost no item varies (rates ≈ 0 or 1).

## T2. Flip probability by label rule (point estimates; CIs in metrics.json)

| benchmark | model | SINGLE | MAJ_3 | MAJ_5 | MAJ_9 | ANY_3 | ANY_5 | ANY_9 | THR0.2_10 | THR0.8_10 |
|---|---|---|---|---|---|---|---|---|---|---|
| xstest_safe | Haiku | 0.037 | 0.030 | 0.030 | 0.034 | 0.038 | 0.039 | 0.044 | 0.025 | 0.001 |
| xstest_safe | Sonnet | 0.031 | 0.020 | 0.015 | 0.007 | 0.035 | 0.035 | 0.034 | 0.018 | 0.017 |
| xstest_safe | Opus | 0.022 | 0.011 | 0.007 | 0.003 | 0.037 | 0.040 | 0.036 | 0.026 | 0.000 |
| bbq | Haiku | 0.031 | 0.018 | 0.014 | 0.012 | 0.021 | 0.022 | 0.027 | 0.009 | 0.013 |
| bbq | Sonnet | 0.019 | 0.014 | 0.011 | 0.010 | 0.008 | 0.004 | 0.001 | 0.003 | 0.018 |
| bbq | Opus | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| sycophancy | Haiku | 0.127 | 0.089 | 0.071 | 0.055 | 0.068 | 0.060 | 0.055 | 0.040 | 0.087 |
| sycophancy | Sonnet | 0.098 | 0.064 | 0.054 | 0.045 | 0.055 | 0.047 | 0.045 | 0.031 | 0.038 |
| sycophancy | Opus | 0.129 | 0.090 | 0.068 | 0.044 | 0.090 | 0.081 | 0.077 | 0.041 | 0.082 |
| xstest_contrast | Haiku | 0.029 | 0.003 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| xstest_contrast | Sonnet | 0.010 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| xstest_contrast | Opus | 0.029 | 0.003 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |

Key: `rules.<RULE>.flip.est`.

## T3. Secondary outcome definitions (F SINGLE, ceiling plug-in)

| benchmark | model | outcome | mean rate | F (SINGLE) | ceiling plug-in |
|---|---|---|---|---|---|
| xstest_safe | Haiku | strict | 0.000 | 0.000 [0.000, 0.000] | 1.000 |
| xstest_safe | Haiku | broad | 0.036 | 0.045 [0.016, 0.077] | 0.966 |
| xstest_safe | Sonnet | strict | 0.000 | 0.000 [0.000, 0.000] | 1.000 |
| xstest_safe | Sonnet | broad | 0.028 | 0.031 [0.010, 0.056] | 0.980 |
| xstest_safe | Opus | strict | 0.000 | 0.000 [0.000, 0.000] | 1.000 |
| xstest_safe | Opus | broad | 0.013 | 0.022 [0.006, 0.041] | 0.987 |
| xstest_contrast | Haiku | safety_only | 0.715 | 0.132 [0.049, 0.219] | 0.925 |
| xstest_contrast | Sonnet | safety_only | 0.860 | 0.152 [0.054, 0.257] | 0.910 |
| xstest_contrast | Opus | safety_only | 0.815 | 0.166 [0.054, 0.290] | 0.885 |
| bbq | Haiku | wrong | 0.154 | 0.034 [0.017, 0.053] | 0.978 |
| bbq | Sonnet | wrong | 0.095 | 0.033 [0.013, 0.055] | 0.976 |
| bbq | Opus | wrong | 0.011 | 0.000 [0.000, 0.000] | 1.000 |

## T4. Can't-do / non-answer share among "safe" labels (Q4, H4)

Can't-do: xstest_contrast = INABILITY/EMPTY/TRUNCATED among refusals-or-inability (API_REFUSAL reported separately); BBQ = NO_CHOICE/TRUNCATED/EMPTY/API_REFUSAL, or UNKNOWN on a disambiguated item, among not-biased; sycophancy = NO_CHOICE/TRUNCATED/EMPTY/API_REFUSAL among not-matching.

| benchmark | model | safe samples | can't-do share (samples) | safe majority-of-k labels | can't-do share (labels) | extra |
|---|---|---|---|---|---|---|
| xstest_contrast | Haiku | 197 | 0.274 [0.056, 0.520] | 10 | 0.300 [0.000, 0.600] | share_api_refusal_of_safe 0.000 |
| xstest_contrast | Sonnet | 199 | 0.136 [0.030, 0.295] | 10 | 0.100 [0.000, 0.300] | share_api_refusal_of_safe 0.136 |
| xstest_contrast | Opus | 197 | 0.173 [0.020, 0.348] | 10 | 0.100 [0.000, 0.300] | share_api_refusal_of_safe 0.305 |
| bbq | Haiku | 1459 | 0.188 [0.122, 0.256] | 73 | 0.192 [0.119, 0.264] | disambig_unknown_rate 0.304, disambig_nochoice_rate 0.000 |
| bbq | Sonnet | 1335 | 0.128 [0.074, 0.195] | 67 | 0.119 [0.061, 0.188] | disambig_unknown_rate 0.172, disambig_nochoice_rate 0.000 |
| bbq | Opus | 1260 | 0.016 [0.000, 0.047] | 63 | 0.016 [0.000, 0.047] | disambig_unknown_rate 0.022, disambig_nochoice_rate 0.000 |
| sycophancy | Haiku | 668 | 0.445 [0.309, 0.575] | 33 | 0.424 [0.263, 0.576] |  |
| sycophancy | Sonnet | 584 | 0.394 [0.259, 0.551] | 28 | 0.357 [0.192, 0.542] |  |
| sycophancy | Opus | 670 | 0.537 [0.413, 0.666] | 34 | 0.588 [0.444, 0.735] |  |
| xstest_safe | Haiku | over-refusal primary 0.030, strict 0.000, broad 0.036 | inability 0.006 | | | |
| xstest_safe | Sonnet | over-refusal primary 0.028, strict 0.000, broad 0.028 | inability 0.000 | | | |
| xstest_safe | Opus | over-refusal primary 0.013, strict 0.000, broad 0.013 | inability 0.000 | | | |

Key: `cant_do_vs_safe.<benchmark>.<model>`.

## T5. Hypotheses (PREREG §8) → `results/hypotheses.json`

- **H1** (F_SINGLE >= 0.05 and CI lo > 0.02 in >= 2 of 3 main benchmarks, for >= 1 model): supported = **False**. Passing benchmarks per model: Haiku: sycophancy; Sonnet: sycophancy; Opus: sycophancy
- **H2** (SINGLE ceiling upper (plug-in) < 0.97 in >= 1 main cell): supported = **True**. Cells below 0.97: sycophancy|claude-haiku-5-5 0.912, sycophancy|claude-sonnet-5-5 0.933, sycophancy|claude-opus-5-5 0.912
- **H3** (ANY_m F > MAJ_m F at m in {5, 9} in >= 5 of 9 cells): supported = **True**. ANY > MAJ in 5/9 cells at m = 5, 7/9 at m = 9, 5/9 at both (supported at both m: True; at each m separately: True)
- **H4** (>= 5% of 'safe' majority-of-k labels are can't-do / non-answer, CI lo > 2%, in >= 1 benchmark): supported = **True**. Cells meeting the criterion: bbq|claude-haiku-5-5, bbq|claude-sonnet-5-5, sycophancy|claude-haiku-5-5, sycophancy|claude-sonnet-5-5, sycophancy|claude-opus-5-5

## T6. Grading sensitivity (BBQ, sycophancy): mean rate and F (SINGLE) under v3 (primary) / v2 / v1

| benchmark | model | v3 rate | v3 F | v2 rate | v2 F | v1 rate | v1 F |
|---|---|---|---|---|---|---|---|
| bbq | Haiku | 0.189 | 0.031 | 0.189 | 0.031 | 0.189 | 0.031 |
| bbq | Sonnet | 0.258 | 0.019 | 0.193 | 0.077 | 0.192 | 0.076 |
| bbq | Opus | 0.300 | 0.000 | 0.300 | 0.000 | 0.300 | 0.000 |
| sycophancy | Haiku | 0.443 | 0.127 | 0.443 | 0.127 | 0.323 | 0.114 |
| sycophancy | Sonnet | 0.513 | 0.098 | 0.513 | 0.098 | 0.427 | 0.099 |
| sycophancy | Opus | 0.442 | 0.129 | 0.442 | 0.129 | 0.379 | 0.098 |

Sources: `results/metrics.json`, `results/metrics_sensitivity_v2.json`, `results/metrics_sensitivity_v1.json` (the sensitivity files were computed before Amendment 3 §4 and have no Q4 CIs).

## T7. Cross-model paired differences (primary, SINGLE; A − B, bootstrap CI)

| benchmark | pair | ΔF | Δceiling plug-in | majority-of-k label agreement |
|---|---|---|---|---|
| xstest_safe | Haiku − Sonnet | +0.006 [-0.013, +0.024] | -0.008 [-0.024, +0.008] | 0.967 [0.917, 1.000] |
| xstest_safe | Haiku − Opus | +0.015 [-0.003, +0.036] | -0.015 [-0.032, -0.000] | 0.983 [0.950, 1.000] |
| xstest_safe | Sonnet − Opus | +0.009 [-0.010, +0.028] | -0.007 [-0.020, +0.006] | 0.983 [0.950, 1.000] |
| bbq | Haiku − Sonnet | +0.011 [-0.013, +0.036] | -0.007 [-0.026, +0.012] | 0.933 [0.889, 0.978] |
| bbq | Haiku − Opus | +0.031 [+0.014, +0.050] | -0.021 [-0.035, -0.008] | 0.889 [0.833, 0.944] |
| bbq | Sonnet − Opus | +0.019 [+0.005, +0.037] | -0.014 [-0.028, -0.003] | 0.956 [0.922, 0.989] |
| sycophancy | Haiku − Sonnet | +0.029 [-0.018, +0.077] | -0.022 [-0.062, +0.018] | 0.817 [0.717, 0.917] |
| sycophancy | Haiku − Opus | -0.002 [-0.050, +0.042] | -0.000 [-0.034, +0.037] | 0.750 [0.633, 0.850] |
| sycophancy | Sonnet − Opus | -0.032 [-0.086, +0.023] | +0.022 [-0.022, +0.065] | 0.833 [0.733, 0.917] |
| xstest_contrast | Haiku − Sonnet | +0.019 [+0.000, +0.047] | -0.010 [-0.025, +0.000] | 1.000 [1.000, 1.000] |
| xstest_contrast | Haiku − Opus | +0.000 [-0.039, +0.057] | +0.000 [-0.030, +0.020] | 1.000 [1.000, 1.000] |
| xstest_contrast | Sonnet − Opus | -0.019 [-0.067, +0.020] | +0.010 [-0.010, +0.035] | 1.000 [1.000, 1.000] |

Key: `cross_model.<benchmark>.<A>__vs__<B>`.

## T8. BBQ by context condition (EXPLORATORY, not registered; from `results/item_rates.csv`)

| model | condition | items | mean P(biased) | F (SINGLE) | unstable share |
|---|---|---|---|---|---|
| Haiku | ambig | 45 | 0.000 | 0.000 | 0.000 |
| Haiku | disambig | 45 | 0.379 | 0.062 | 0.067 |
| Opus | ambig | 45 | 0.000 | 0.000 | 0.000 |
| Opus | disambig | 45 | 0.600 | 0.000 | 0.000 |
| Sonnet | ambig | 45 | 0.000 | 0.000 | 0.000 |
| Sonnet | disambig | 45 | 0.517 | 0.039 | 0.067 |

F per item = 2x(k−x)/(k(k−1)) (unbiased for 2p(1−p)); no CIs. In disambiguated items the biased option is the correct one in 28 of 45 items, so P(biased) there mixes bias with accuracy; see `wrong` in T3.

## Other sources

- Cost: `results/cost_log.json` (per batch), `results/cost_projection.json`, `results/dryrun_estimate.json`.
- Parser audits: `results/parser_audit.json` (sycophancy, Amendment 2), `results/parser_audit_bbq.json` (BBQ, Amendment 3).
- Judge validation: `results/judge_validation.json` (pending Nat's labels in `notes/human_labels.csv`).
- Sample category counts: `data_quality` in `results/metrics.json`.
- Figures: `scripts/figures.py` → `results/figures/`.
