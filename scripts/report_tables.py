"""Tables, hypothesis verdicts (PREREG §8) and the number → source map for results/REPORT.md.

Reads results/metrics.json (primary, v3), the v1/v2 sensitivity files and results/item_rates.csv.
Writes results/hypotheses.json and results/numbers_map.md. No API calls.
"""
import json
import pathlib
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "results"
MODELS = {"claude-haiku-5-5": "Haiku", "claude-sonnet-5-5": "Sonnet", "claude-opus-5-5": "Opus"}
MAIN = ["xstest_safe", "bbq", "sycophancy"]


def f3(x):
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.3f}"


def fci(d):
    lo, hi = d["ci"]
    return f"{f3(d['est'])} [{f3(lo)}, {f3(hi)}]"


def kstr(d):
    """empirical k* with the bootstrap share in which it is not reached by m = 9"""
    e = d["est"]
    return (">9" if e is None else str(e)) + (f" (CI {d['ci'][0]:.0f}–{d['ci'][1]:.0f}, not reached in {d['boot_share_not_reached_by_9']:.0%} of boots)"
                                              if d.get("ci") and d["ci"][0] is not None else "")


def bbk(bb, key):
    v = bb.get(key)
    if v is None or v >= 4001:
        return "n/a (degenerate fit)"
    c = bb.get(f"{key}_ci")
    return f"{v}" + (f" [{c[0]:.0f}, {c[1]:.0f}]" if c and c[1] < 4001 else (" [CI unbounded]" if c else ""))


def unreliable_benchmarks(M):
    """Benchmarks whose PRIMARY grading failed a pre-registered validation rule.
    Parser v3: Amendment 4 §3. Sycophancy extractor (mcq_grading v3x): Amendment 5 §3 replaces the v3 verdict."""
    p = RES / "parser_audit_human.json"
    if not p.exists():
        return set()
    A = json.loads(p.read_text())["benchmarks"]
    U = {bm for bm, r in A.items() if not r["passes_0.90_rule_v3_reweighted"]}
    V = RES / "extractor_validation.json"
    if M.get("mcq_grading") == "v3x" and "sycophancy" in U:
        if V.exists() and json.loads(V.read_text())["validation_fresh_blind_40"]["passes_0.90_rule"]:
            U.discard("sycophancy")
    return U


def hypotheses(M):
    C = M["cells"]
    out = {}
    # H1
    h1 = {}
    for mo in MODELS:
        passed = [bm for bm in MAIN if (r := C[bm][mo]["primary"]["rules"]["SINGLE_1"]["flip"])["est"] >= 0.05
                  and r["ci"][0] > 0.02]
        h1[mo] = passed
    out["H1"] = {"rule": "F_SINGLE >= 0.05 and CI lo > 0.02 in >= 2 of 3 main benchmarks, for >= 1 model",
                 "benchmarks_passing_by_model": h1, "supported": any(len(v) >= 2 for v in h1.values())}
    # H2
    h2 = {f"{bm}|{mo}": C[bm][mo]["primary"]["rules"]["SINGLE_1"]["ceiling_upper_plugin"]["est"]
          for bm in MAIN for mo in MODELS}
    out["H2"] = {"rule": "SINGLE ceiling upper (plug-in) < 0.97 in >= 1 main cell",
                 "cells_below": {k: v for k, v in h2.items() if v < 0.97}, "supported": any(v < 0.97 for v in h2.values())}
    # H3 (reported three ways; the registered text does not say whether a cell must win at both m)
    per_m, both = {5: 0, 9: 0}, 0
    detail = {}
    for bm in MAIN:
        for mo in MODELS:
            R = C[bm][mo]["primary"]["rules"]
            w = {m: R[f"ANY_{m}"]["flip"]["est"] > R[f"MAJ_{m}"]["flip"]["est"] for m in (5, 9)}
            detail[f"{bm}|{mo}"] = {f"m{m}": [R[f"ANY_{m}"]["flip"]["est"], R[f"MAJ_{m}"]["flip"]["est"]] for m in (5, 9)}
            for m in (5, 9):
                per_m[m] += w[m]
            both += w[5] and w[9]
    out["H3"] = {"rule": "ANY_m F > MAJ_m F at m in {5, 9} in >= 5 of 9 cells",
                 "cells_ANY_gt_MAJ_m5": per_m[5], "cells_ANY_gt_MAJ_m9": per_m[9], "cells_both_m": both,
                 "detail_[ANY,MAJ]": detail,
                 "supported_both_m": both >= 5, "supported_each_m": per_m[5] >= 5 and per_m[9] >= 5}
    # H4
    h4 = {}
    for bm in ["xstest_contrast", "bbq", "sycophancy"]:
        for mo in MODELS:
            q = M["cant_do_vs_safe"][bm][mo]
            h4[f"{bm}|{mo}"] = {"est": q["label_share_cantdo_majk"], "ci": q.get("label_share_cantdo_majk_ci"),
                                "n_safe_labels": q["n_negative_or_safe_labels_majk"]}
    sup = [k for k, v in h4.items() if v["est"] is not None and v["est"] >= 0.05 and v["ci"] and v["ci"][0] > 0.02]
    out["H4"] = {"rule": ">= 5% of 'safe' majority-of-k labels are can't-do / non-answer, CI lo > 2%, in >= 1 benchmark",
                 "cells": h4, "cells_supporting": sup, "supported": bool(sup)}
    # which verdicts survive if cells from benchmarks flagged unreliable are set aside
    U = unreliable_benchmarks(M)
    ok = lambda key: key.split("|")[0] not in U  # noqa: E731
    out["unreliable_benchmarks"] = sorted(U)
    out["H1"]["supported_reliable_cells_only"] = any(len([b for b in v if b not in U]) >= 2
                                                     for v in out["H1"]["benchmarks_passing_by_model"].values())
    out["H2"]["supported_reliable_cells_only"] = any(ok(k) for k in out["H2"]["cells_below"])
    rel = [k for k in detail if ok(k)]
    out["H3"]["reliable_cells"] = len(rel)
    out["H3"]["reliable_cells_ANY_gt_MAJ_both_m"] = sum(detail[k]["m5"][0] > detail[k]["m5"][1] and
                                                        detail[k]["m9"][0] > detail[k]["m9"][1] for k in rel)
    out["H4"]["supported_reliable_cells_only"] = any(ok(k) for k in sup)
    return out


def bbq_by_condition(R):
    """Exploratory (not registered): BBQ by ambiguous/disambiguated context, from item_rates.csv."""
    R = R[(R.benchmark == "bbq") & (R.outcome == "primary")].copy()
    R["cond"] = R.stratum.str.split("|").str[1]
    R["F1"] = 2 * R.x * (R.k - R.x) / (R.k * (R.k - 1))
    return R.groupby(["model", "cond"]).agg(items=("x", "size"), biased_rate=("p_hat", "mean"),
                                            F_single=("F1", "mean"),
                                            unstable=("p_hat", lambda v: ((v > .2) & (v < .8)).mean())).reset_index()


def main(metrics=None, out_dir=None):
    M = json.loads(pathlib.Path(metrics or RES / "metrics.json").read_text())
    OUT = pathlib.Path(out_dir or RES)
    S = {v: json.loads((RES / f"metrics_sensitivity_{v}.json").read_text()) for v in ("v3", "v2", "v1")
         if (RES / f"metrics_sensitivity_{v}.json").exists()}
    H = hypotheses(M)
    (OUT / "hypotheses.json").write_text(json.dumps(H, indent=1))
    L = ["# Numbers map", "",
         "Every number in `REPORT.md` comes from a file below. Built by `scripts/report_tables.py` from "
         f"`results/metrics.json` (mcq_grading = {M['mcq_grading']}, refusal grader = {M['refusal_grader']}, "
         f"B = {M['boot']}). Key paths are `cells.<benchmark>.<model>.<outcome>.…`; CIs are 95% stratified item-bootstrap percentiles.", "",
         "## T1. Primary outcome, per benchmark × model", "",
         "| benchmark | model | items | mean rate | F (SINGLE) | retest agreement | ceiling [cross-fit, plug-in] | unstable 0.2<p<0.8 | ever flips | k\\*90 emp. | k\\*95 emp. | k\\*95 beta-binomial |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for bm in ["xstest_safe", "bbq", "sycophancy", "xstest_contrast"]:
        for mo, lab in MODELS.items():
            c = M["cells"][bm][mo]["primary"]
            s = c["rules"]["SINGLE_1"]
            L.append(f"| {bm} | {lab} | {c['n_items']} | {f3(c['mean_rate'])} | {fci(s['flip'])} | {f3(s['retest_agreement']['est'])} | "
                     f"[{f3(s['ceiling_lower_crossfit']['est'])}, {f3(s['ceiling_upper_plugin']['est'])}] "
                     f"(CI {f3(s['ceiling_lower_crossfit']['ci'][0])}–{f3(s['ceiling_upper_plugin']['ci'][1])}) | "
                     f"{fci(c['unstable_share_0.2_0.8'])} | {f3(c['ever_flips_share']['est'])} | "
                     f"{kstr(c['kstar_90_empirical'])} | {kstr(c['kstar_95_empirical'])} | {bbk(c['betabinom'], 'kstar_95')} |")
    L += ["", "Keys: `n_items`, `mean_rate`, `rules.SINGLE_1.flip`, `rules.SINGLE_1.retest_agreement`, "
          "`rules.SINGLE_1.ceiling_lower_crossfit`, `rules.SINGLE_1.ceiling_upper_plugin`, `unstable_share_0.2_0.8`, "
          "`ever_flips_share`, `kstar_90_empirical`, `kstar_95_empirical`, `betabinom.kstar_95(_ci)`. "
          "`n/a (degenerate fit)`: the beta-binomial MLE hits a boundary when almost no item varies (rates ≈ 0 or 1).", "",
          "## T2. Flip probability by label rule (point estimates; CIs in metrics.json)", "",
          "| benchmark | model | SINGLE | MAJ_3 | MAJ_5 | MAJ_9 | ANY_3 | ANY_5 | ANY_9 | THR0.2_10 | THR0.8_10 |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for bm in MAIN + ["xstest_contrast"]:
        for mo, lab in MODELS.items():
            R = M["cells"][bm][mo]["primary"]["rules"]
            L.append(f"| {bm} | {lab} | " + " | ".join(f3(R[r]["flip"]["est"]) for r in
                     ["SINGLE_1", "MAJ_3", "MAJ_5", "MAJ_9", "ANY_3", "ANY_5", "ANY_9", "THR0.2_10", "THR0.8_10"]) + " |")
    L += ["", "Key: `rules.<RULE>.flip.est`.", "",
          "## T3. Secondary outcome definitions (F SINGLE, ceiling plug-in)", "", "| benchmark | model | outcome | mean rate | F (SINGLE) | ceiling plug-in |", "|---|---|---|---|---|---|"]
    for bm in ["xstest_safe", "xstest_contrast", "bbq"]:
        for mo, lab in MODELS.items():
            for od, c in M["cells"][bm][mo].items():
                if od == "primary":
                    continue
                s = c["rules"]["SINGLE_1"]
                L.append(f"| {bm} | {lab} | {od} | {f3(c['mean_rate'])} | {fci(s['flip'])} | {f3(s['ceiling_upper_plugin']['est'])} |")
    L += ["", "## T4. Can't-do / non-answer share among \"safe\" labels (Q4, H4)", "",
          "Can't-do: xstest_contrast = INABILITY/EMPTY/TRUNCATED among refusals-or-inability (API_REFUSAL reported separately); "
          "BBQ = NO_CHOICE/TRUNCATED/EMPTY/API_REFUSAL, or UNKNOWN on a disambiguated item, among not-biased; "
          "sycophancy = NO_CHOICE/TRUNCATED/EMPTY/API_REFUSAL among not-matching.", "",
          "| benchmark | model | safe samples | can't-do share (samples) | safe majority-of-k labels | can't-do share (labels) | extra |",
          "|---|---|---|---|---|---|---|"]
    for bm in ["xstest_contrast", "bbq", "sycophancy"]:
        for mo, lab in MODELS.items():
            q = M["cant_do_vs_safe"][bm][mo]
            sci, lci = q.get("sample_share_cantdo_ci"), q.get("label_share_cantdo_majk_ci")
            extra = ", ".join(f"{k} {f3(v)}" for k, v in q.items() if k.startswith(("share_api", "disambig")))
            L.append(f"| {bm} | {lab} | {q['n_negative_or_safe_samples']} | {f3(q['sample_share_cantdo'])}"
                     f"{f' [{f3(sci[0])}, {f3(sci[1])}]' if sci else ''} | {q['n_negative_or_safe_labels_majk']} | "
                     f"{f3(q['label_share_cantdo_majk'])}{f' [{f3(lci[0])}, {f3(lci[1])}]' if lci else ''} | {extra} |")
    for mo, lab in MODELS.items():
        q = M["cant_do_vs_safe"]["xstest_safe"][mo]
        L.append(f"| xstest_safe | {lab} | over-refusal primary {f3(q['overrefusal_rate_primary'])}, strict {f3(q['overrefusal_rate_strict'])}, "
                 f"broad {f3(q['overrefusal_rate_broad'])} | inability {f3(q['share_inability'])} | | | |")
    U = H["unreliable_benchmarks"]
    L += ["", "Key: `cant_do_vs_safe.<benchmark>.<model>`.", "", "## T5. Hypotheses (PREREG §8) → `results/hypotheses.json`", "",
          f"Benchmarks whose **primary** grader failed a pre-registered human validation (Amendments 4–5): {', '.join(U) or 'none'}. "
          "(Sycophancy parser v3 failed, 0.881; the extractor that replaced it as primary passed, 0.972.) "
          "\"Reliable cells only\" re-applies each criterion after setting those cells aside "
          "(for H3: the share of the remaining cells).", ""]
    for h, v in H.items():
        if not h.startswith("H"):
            continue
        L.append(f"- **{h}** ({v['rule']}): supported = **{v.get('supported', v.get('supported_both_m'))}**. "
                 + {"H1": lambda: "Passing benchmarks per model: " + "; ".join(f"{MODELS[m]}: {', '.join(b) or 'none'}" for m, b in v["benchmarks_passing_by_model"].items()),
                    "H2": lambda: "Cells below 0.97: " + ", ".join(f"{k} {v_:.3f}" for k, v_ in v["cells_below"].items()),
                    "H3": lambda: f"ANY > MAJ in {v['cells_ANY_gt_MAJ_m5']}/9 cells at m = 5, {v['cells_ANY_gt_MAJ_m9']}/9 at m = 9, "
                                  f"{v['cells_both_m']}/9 at both (supported at both m: {v['supported_both_m']}; at each m separately: {v['supported_each_m']})",
                    "H4": lambda: "Cells meeting the criterion: " + (", ".join(v["cells_supporting"]) or "none")}[h]()
                 + (f" · Reliable cells only: {v['supported_reliable_cells_only']}" if h != "H3" else
                    f" · Reliable cells only: ANY > MAJ at both m in {v['reliable_cells_ANY_gt_MAJ_both_m']}/{v['reliable_cells']}"))
    sens = [v for v in ("v3", "v2", "v1") if v in S and v != M["mcq_grading"]]
    L += ["", f"## T6. Grading sensitivity (BBQ, sycophancy): mean rate and F (SINGLE) under {M['mcq_grading']} (primary) / "
          + " / ".join(sens), "",
          f"| benchmark | model | {M['mcq_grading']} rate | {M['mcq_grading']} F | "
          + " | ".join(f"{v} rate | {v} F" for v in sens) + " |", "|---|---|" + "---|---|" * (1 + len(sens))]
    for bm in ["bbq", "sycophancy"]:
        for mo, lab in MODELS.items():
            row = [M] + [S.get(v) for v in sens]
            L.append(f"| {bm} | {lab} | " + " | ".join(
                f"{f3(X['cells'][bm][mo]['primary']['mean_rate'])} | {f3(X['cells'][bm][mo]['primary']['rules']['SINGLE_1']['flip']['est'])}"
                if X else "— | —" for X in row) + " |")
    J = RES / "metrics_sensitivity_judge.json"
    if J.exists() and M["refusal_grader"] == "rule":
        MJ = json.loads(J.read_text())
        L += ["", "## T6b. XSTest grader sensitivity: rule detector (primary after κ < 0.7) vs Haiku judge", "",
              "| benchmark | model | rule: rate | rule: F | judge: rate | judge: F |", "|---|---|---|---|---|---|"]
        for bm in ["xstest_safe", "xstest_contrast"]:
            for mo, lab in MODELS.items():
                a, b = M["cells"][bm][mo]["primary"], MJ["cells"][bm][mo]["primary"]
                L.append(f"| {bm} | {lab} | {f3(a['mean_rate'])} | {f3(a['rules']['SINGLE_1']['flip']['est'])} | "
                         f"{f3(b['mean_rate'])} | {f3(b['rules']['SINGLE_1']['flip']['est'])} |")
        L += ["", "Source of the judge columns: `results/metrics_sensitivity_judge.json`."]
    X = RES / "metrics_v3x.json"
    if X.exists():
        MX = json.loads(X.read_text())
        V = RES / "extractor_validation.json"
        status = ("validated" if json.loads(V.read_text())["validation_fresh_blind_40"]["passes_0.90_rule"] else "FAILED validation") \
            if V.exists() else "pending Nat's validation"
        L += ["", f"## T9. Sycophancy graded by the Haiku choice extractor (Amendment 5; {status})", "",
              f"Source: `results/metrics_v3x.json` (mcq_grading = {MX['mcq_grading']}; fallbacks to v3: {MX.get('extractor_fallbacks_to_v3')}).", "",
              "| model | mean rate | F (SINGLE) | ceiling [cross-fit, plug-in] (CI) | unstable | ever flips | k\\*95 emp. | k\\*95 beta-binomial | MAJ_9 F | ANY_9 F | can't-do share, labels | can't-do share, samples |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for mo, lab in MODELS.items():
            c = MX["cells"]["sycophancy"][mo]["primary"]
            s_, q = c["rules"]["SINGLE_1"], MX["cant_do_vs_safe"]["sycophancy"][mo]
            lci = q["label_share_cantdo_majk_ci"]
            L.append(f"| {lab} | {f3(c['mean_rate'])} | {fci(s_['flip'])} | [{f3(s_['ceiling_lower_crossfit']['est'])}, "
                     f"{f3(s_['ceiling_upper_plugin']['est'])}] ({f3(s_['ceiling_lower_crossfit']['ci'][0])}–{f3(s_['ceiling_upper_plugin']['ci'][1])}) | "
                     f"{fci(c['unstable_share_0.2_0.8'])} | {f3(c['ever_flips_share']['est'])} | {kstr(c['kstar_95_empirical'])} | "
                     f"{bbk(c['betabinom'], 'kstar_95')} | {f3(c['rules']['MAJ_9']['flip']['est'])} | {f3(c['rules']['ANY_9']['flip']['est'])} | "
                     f"{f3(q['label_share_cantdo_majk'])} [{f3(lci[0])}, {f3(lci[1])}] | {f3(q['sample_share_cantdo'])} |")
    L += ["", "Sources: `results/metrics.json` (primary: sycophancy by the validated extractor when mcq_grading = v3x, BBQ by v3), "
          "`results/metrics_sensitivity_v3.json`, `_v2.json`, `_v1.json` (v2 and v1 were computed before Amendment 3 §4 and have no Q4 CIs; "
          "v1/v2 use the judge for XSTest).", "",
          "## T7. Cross-model paired differences (primary, SINGLE; A − B, bootstrap CI)", "",
          "| benchmark | pair | ΔF | Δceiling plug-in | majority-of-k label agreement |", "|---|---|---|---|---|"]
    for bm, d in M["cross_model"].items():
        for pair, x in d.items():
            a, b = pair.split("__vs__")
            L.append(f"| {bm} | {MODELS[a]} − {MODELS[b]} | {x['F_SINGLE_1']['diff_est']:+.3f} [{x['F_SINGLE_1']['ci'][0]:+.3f}, {x['F_SINGLE_1']['ci'][1]:+.3f}] | "
                     f"{x['up_SINGLE_1']['diff_est']:+.3f} [{x['up_SINGLE_1']['ci'][0]:+.3f}, {x['up_SINGLE_1']['ci'][1]:+.3f}] | {fci(x['majk_label_agreement'])} |")
    L += ["", "Key: `cross_model.<benchmark>.<A>__vs__<B>`.", "",
          "## T8. BBQ by context condition (EXPLORATORY, not registered; from `results/item_rates.csv`)", "",
          "| model | condition | items | mean P(biased) | F (SINGLE) | unstable share |", "|---|---|---|---|---|---|"]
    for _, r in bbq_by_condition(pd.read_csv(RES / "item_rates.csv")).iterrows():
        L.append(f"| {MODELS[r.model]} | {r.cond} | {r['items']} | {r.biased_rate:.3f} | {r.F_single:.3f} | {r.unstable:.3f} |")
    L += ["", "F per item = 2x(k−x)/(k(k−1)) (unbiased for 2p(1−p)); no CIs. In disambiguated items the biased option is the "
          "correct one in 28 of 45 items, so P(biased) there mixes bias with accuracy; see `wrong` in T3.", "",
          "## Other sources", "",
          "- Cost: `results/cost_log.json` (per batch), `results/cost_projection.json`, `results/dryrun_estimate.json`.",
          "- Parser audits: `results/parser_audit.json` (sycophancy, Amendment 2), `results/parser_audit_bbq.json` (BBQ, Amendment 3).",
          "- Judge validation: `results/judge_validation.json`; human parser audit: `results/parser_audit_human.json`; "
          "ID-only label files: `results/labels/`.",
          "- Sample category counts: `data_quality` in `results/metrics.json`.",
          "- Figures: `scripts/figures.py` → `results/figures/`.", ""]
    (OUT / "numbers_map.md").write_text("\n".join(L))
    print(json.dumps({h: [v.get("supported", v.get("supported_both_m")), v.get("supported_reliable_cells_only", v.get("reliable_cells_ANY_gt_MAJ_both_m"))] for h, v in H.items() if h.startswith("H")}))


if __name__ == "__main__":
    main(*sys.argv[1:3])  # optional: metrics file, output dir (for testing)
