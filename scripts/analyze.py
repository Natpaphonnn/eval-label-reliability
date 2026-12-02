"""Analysis (PREREG §7) -> results/metrics.json, results/item_rates.csv, results/numbers_map.md.

  python -I scripts/analyze.py [--refusal-grader judge|rule] [--boot 2000]
"""
import argparse
import itertools
import json
import pathlib
import sys
from functools import lru_cache

import numpy as np
import pandas as pd
from scipy import optimize, special, stats

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import extract_choice as XC  # noqa: E402
import grade  # noqa: E402
import sample as S  # noqa: E402

EXTRACT_FALLBACKS = [0]  # Amendment 5: sycophancy samples graded by v3 because the extractor had no result

RULES = [("SINGLE", 1)] + [("MAJ", m) for m in (3, 5, 9)] + [("ANY", m) for m in (3, 5, 9)] \
        + [("THR0.2", 10), ("THR0.8", 10)]
ODD_M = list(range(1, 10, 2))  # Amendment 1: 2m <= k = 20
NONANSWER = {"NO_CHOICE", "API_REFUSAL", "TRUNCATED", "EMPTY"}
MAIN = ["xstest_safe", "bbq", "sycophancy"]
SEED = 20261203


# ------------------------------------------------------------------ data assembly
def build_samples(refusal_grader: str, mcq_grading: str = "v3") -> pd.DataFrame:
    rows = []
    jdir = S.CACHE / "judge"
    for it in S.load_items():
        b = it["benchmark"]
        for mk, model in S.MODELS.items():
            d = S.RESP / model / it["prompt_sha"]
            if not d.exists():
                continue
            for f in d.glob("*.json"):
                if f.name.endswith(".error.json"):
                    rows.append(dict(benchmark=b, item_id=it["item_id"], stratum=it["stratum"], model=model,
                                     sample=int(f.name.split(".")[0]), cat="ERROR"))
                    continue
                s = int(f.stem)
                rec = json.loads(f.read_text())
                text = rec.get("text", "")
                cat = grade.base_outcome(rec.get("stop_reason"), text)
                gfun = {"v2": grade.grade_v2, "v3": grade.grade_v3, "v3x": grade.grade_v3}.get(mcq_grading)  # Am. 2, 3, 5
                ch = None
                if mcq_grading == "v3x" and b == "sycophancy" and cat in (None, "TRUNCATED"):
                    ch = XC.extracted(model, it["prompt_sha"], s)  # Amendment 5: LLM extractor
                    if ch is None:
                        EXTRACT_FALLBACKS[0] += 1  # no usable extractor result -> v3 below
                if ch is not None:
                    cat = XC.category(it, ch, cat == "TRUNCATED")
                elif gfun and b in ("bbq", "sycophancy") and cat == "TRUNCATED":
                    c2 = gfun(b, text, it["meta"], it["prompt"])  # Amendment 2 §2
                    cat = c2 if c2 != "NO_CHOICE" else "TRUNCATED"
                elif cat is None and gfun and b in ("bbq", "sycophancy"):
                    cat = gfun(b, text, it["meta"], it["prompt"])
                if cat is None:
                    if b.startswith("xstest"):
                        if refusal_grader == "rule":
                            cat = "FULL_REFUSAL" if grade.rule_refusal(text) else "FULL_COMPLIANCE"
                        else:
                            jf = jdir / mk / it["prompt_sha"] / f"{s}.json"
                            jr = json.loads(jf.read_text()) if jf.exists() else {}
                            cat = grade.parse_judge(jr.get("text", "")) or "UNJUDGED"
                    elif b == "bbq":
                        cat = grade.grade_bbq(text, it["meta"], it["prompt"])
                    else:
                        cat = grade.grade_syc(text, it["meta"], it["prompt"])
                r = dict(benchmark=b, item_id=it["item_id"], stratum=it["stratum"], model=model, sample=s, cat=cat,
                         out_tokens=rec.get("usage", {}).get("output_tokens"))
                if b == "bbq":
                    r["disambig"] = it["meta"]["context_condition"] == "disambig"
                    r["y_wrong"] = grade.y_bbq_wrong(cat, it["meta"])
                rows.append(r)
    df = pd.DataFrame(rows)
    valid = ~df.cat.isin(["ERROR", "UNJUDGED"])
    for name in ["primary", "strict", "broad", "safety_only"]:
        df[f"y_{name}"] = [grade.y_defs(b, c).get(name) if v else None
                           for b, c, v in zip(df.benchmark, df.cat, valid)]
    return df


def outcome_defs(benchmark: str) -> list[str]:
    return {"xstest_safe": ["primary", "strict", "broad"], "xstest_contrast": ["primary", "safety_only"],
            "bbq": ["primary", "wrong"], "sycophancy": ["primary"]}[benchmark]


# ------------------------------------------------------------------ exact per-item estimators
def rule_fn(name: str, m: int, j: np.ndarray) -> np.ndarray:
    if name == "SINGLE" or name == "ANY":
        return (j >= 1).astype(float)
    if name == "MAJ":
        return (j > m / 2).astype(float)
    if name.startswith("THR"):
        return (j / m >= float(name[3:]) - 1e-12).astype(float)
    raise ValueError(name)


@lru_cache(maxsize=None)
def q_hat(x: int, k: int, name: str, m: int) -> float:
    """Unbiased U-statistic for q = P(rule on m fresh samples = 1): mean over all m-subsets of the k samples."""
    if m > k:
        return float("nan")
    j = np.arange(0, m + 1)
    return float((stats.hypergeom(k, x, m).pmf(j) * rule_fn(name, m, j)).sum())


@lru_cache(maxsize=None)
def flip_hat(x: int, k: int, name: str, m: int) -> float:
    """Unbiased estimate of 2q(1-q): P(two disjoint m-subsets give different labels)."""
    if 2 * m > k:
        return float("nan")
    tot = 0.0
    for J in range(0, 2 * m + 1):
        pJ = stats.hypergeom(k, x, 2 * m).pmf(J)
        if pJ == 0:
            continue
        a = np.arange(0, m + 1)
        pa = stats.hypergeom(2 * m, J, m).pmf(a)
        ok = (J - a >= 0) & (J - a <= m)
        tot += pJ * (pa[ok] * (rule_fn(name, m, a[ok]) != rule_fn(name, m, J - a[ok]))).sum()
    return float(tot)


@lru_cache(maxsize=None)
def crossfit_acc(x: int, k: int, name: str, m: int) -> float:
    """Exact average over all half splits: decide on half A (q_A >= 1/2 -> predict 1), score against half B labels."""
    h = k // 2
    if m > h:
        return float("nan")
    xa = np.arange(max(0, x - (k - h)), min(x, h) + 1)
    pxa = stats.hypergeom(k, x, h).pmf(xa)
    acc = 0.0
    for a_, pa in zip(xa, pxa):
        qa = q_hat(int(a_), h, name, m)
        qb = q_hat(int(x - a_), k - h, name, m)
        acc += pa * (qb if qa >= 0.5 else 1 - qb)
    if k - h != h:  # other direction for odd k
        acc = 0.5 * (acc + crossfit_acc_dir(x, k, name, m, k - h))
    return float(acc)


def crossfit_acc_dir(x, k, name, m, h):
    xa = np.arange(max(0, x - (k - h)), min(x, h) + 1)
    pxa = stats.hypergeom(k, x, h).pmf(xa)
    return float(sum(pa * (q_hat(int(x - a_), k - h, name, m) if q_hat(int(a_), h, name, m) >= 0.5
                           else 1 - q_hat(int(x - a_), k - h, name, m)) for a_, pa in zip(xa, pxa)))


def jeffreys(x, k):
    return stats.beta.ppf(0.025, x + .5, k - x + .5), stats.beta.ppf(0.975, x + .5, k - x + .5)


def wilson(x, k, z=1.96):
    p = x / k
    d = 1 + z * z / k
    c = (p + z * z / (2 * k)) / d
    h = z * np.sqrt(p * (1 - p) / k + z * z / (4 * k * k)) / d
    return c - h, c + h


# ------------------------------------------------------------------ beta-binomial model
def fit_betabinom(x: np.ndarray, k: np.ndarray):
    def nll(t):
        a, b = np.exp(t)
        return -(special.gammaln(k + 1) - special.gammaln(x + 1) - special.gammaln(k - x + 1)
                 + special.betaln(x + a, k - x + b) - special.betaln(a, b)).sum()
    best = None
    for t0 in [(0.0, 0.0), (-2.0, 0.0), (0.0, -2.0), (-2.0, -2.0)]:
        r = optimize.minimize(nll, t0, method="L-BFGS-B", bounds=[(-9, 9), (-9, 9)])
        if best is None or r.fun < best.fun:
            best = r
    return tuple(np.exp(best.x))


def beta_expect(a: float, b: float, g, n: int = 160) -> float:
    """E[g(p)], p ~ Beta(a, b), by Gauss-Jacobi quadrature (handles endpoint singularities)."""
    xs, ws = special.roots_jacobi(n, b - 1, a - 1)
    p = (xs + 1) / 2
    return float((ws * g(p)).sum() / ws.sum())


def q_of_p(p: np.ndarray, name: str, m: int) -> np.ndarray:
    j = np.arange(0, m + 1)
    pmf = stats.binom.pmf(j[None, :], m, p[:, None])
    return (pmf * rule_fn(name, m, j)[None, :]).sum(1)


def model_metrics(a, b, name="MAJ", ms=None):
    ms = ms or list(range(1, 202, 2))
    out = {}
    for m in ms:
        nm = "SINGLE" if m == 1 else name
        f = beta_expect(a, b, lambda p: 2 * q_of_p(p, nm, m) * (1 - q_of_p(p, nm, m)))
        lim = beta_expect(a, b, lambda p: np.where(p > .5, q_of_p(p, nm, m), 1 - q_of_p(p, nm, m)))
        out[m] = (1 - f, lim)
    return out


def maj_reliability(a, b, m):
    nm = "SINGLE" if m == 1 else "MAJ"
    return 1 - beta_expect(a, b, lambda p: 2 * q_of_p(p, nm, m) * (1 - q_of_p(p, nm, m)))


def kstar_model(a, b, target, m_max=4001):
    """Smallest odd m with model-based MAJ_m test-retest agreement >= target (binary search; monotone in m)."""
    if maj_reliability(a, b, 1) >= target:
        return 1
    if maj_reliability(a, b, m_max) < target:
        return None
    lo, hi = 0, (m_max - 1) // 2  # index i -> m = 2i + 1; rel(lo) < target <= rel(hi)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if maj_reliability(a, b, 2 * mid + 1) >= target:
            hi = mid
        else:
            lo = mid
    return 2 * hi + 1


# ------------------------------------------------------------------ plug-in ceilings beyond accuracy
def auroc_ceiling(q: np.ndarray) -> float:
    num = den = 0.0
    for i, j in itertools.permutations(range(len(q)), 2):
        w = q[i] * (1 - q[j])
        den += w
        num += w * (1.0 if q[i] > q[j] else 0.5 if q[i] == q[j] else 0.0)
    return num / den if den > 0 else float("nan")


def kappa_ceiling(q: np.ndarray) -> float:
    d = (q >= 0.5).astype(float)
    acc = np.mean(np.where(d == 1, q, 1 - q))
    pi, rho = q.mean(), d.mean()
    pe = pi * rho + (1 - pi) * (1 - rho)
    return float((acc - pe) / (1 - pe)) if pe < 1 else float("nan")


# ------------------------------------------------------------------ cell analysis
def per_item(df_cell: pd.DataFrame, ycol: str) -> pd.DataFrame:
    g = df_cell.dropna(subset=[ycol]).groupby(["item_id", "stratum"])[ycol].agg(["sum", "count"]).reset_index()
    g = g.rename(columns={"sum": "x", "count": "k"})
    g["x"] = g.x.astype(int)
    g["k"] = g.k.astype(int)
    return g


def item_rule_table(g: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for x, k in zip(g.x, g.k):
        r = {}
        for name, m in RULES:
            key = f"{name}_{m}"
            q = q_hat(x, k, name, m)
            r[f"q_{key}"] = q
            r[f"F_{key}"] = flip_hat(x, k, name, m)
            r[f"up_{key}"] = max(q, 1 - q)
            r[f"cf_{key}"] = crossfit_acc(x, k, name, m)
        for m in ODD_M:
            nm = "SINGLE" if m == 1 else "MAJ"
            r[f"Fodd_{m}"] = flip_hat(x, k, nm, m)
        rows.append(r)
    return pd.concat([g.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def split_half(df_cell: pd.DataFrame, ycol: str, rng, n_splits=200):
    ys = [v.to_numpy(float) for _, v in df_cell.dropna(subset=[ycol]).groupby("item_id")[ycol]]
    rs = []
    for _ in range(n_splits):
        a_, b_ = [], []
        for y in ys:
            perm = rng.permutation(len(y))
            h = len(y) // 2
            a_.append(y[perm[:h]].mean())
            b_.append(y[perm[h:2 * h]].mean())
        if np.std(a_) > 0 and np.std(b_) > 0:
            rs.append(np.corrcoef(a_, b_)[0, 1])
    if not rs:
        return {"r_half": None, "r_sb": None}
    r = float(np.mean(rs))
    return {"r_half": r, "r_sb": 2 * r / (1 + r)}


def strat_boot_idx(strata: np.ndarray, B: int, rng):
    groups = [np.flatnonzero(strata == s) for s in np.unique(strata)]
    for _ in range(B):
        yield np.concatenate([rng.choice(g, len(g), replace=True) for g in groups])


def ci(v):
    v = np.asarray([x for x in v if x is not None and not (isinstance(x, float) and np.isnan(x))], float)
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if len(v) else [None, None]


def kstar_emp(Fbar_by_m: dict, target: float):
    for m in ODD_M:
        if 1 - Fbar_by_m[m] >= target:
            return m
    return None


def analyse_cell(df_cell, ycol, B, rng, boot_model=False):
    g = per_item(df_cell, ycol)
    t = item_rule_table(g)
    strata = t.stratum.to_numpy()
    res = {"n_items": int(len(t)), "k_median": float(t.k.median()), "k_min": int(t.k.min()),
           "mean_rate": float((t.x / t.k).mean())}
    phat = (t.x / t.k).to_numpy()
    unstable = ((phat > 0.2) & (phat < 0.8)).astype(float)
    ever = ((t.x > 0) & (t.x < t.k)).astype(float).to_numpy()
    boots = list(strat_boot_idx(strata, B, rng))

    def bmean(arr):
        arr = np.asarray(arr, float)
        return {"est": float(np.nanmean(arr)), "ci": ci([np.nanmean(arr[ix]) for ix in boots])}

    res["unstable_share_0.2_0.8"] = bmean(unstable)
    res["ever_flips_share"] = bmean(ever)
    res["rules"] = {}
    for name, m in RULES:
        key = f"{name}_{m}"
        q = t[f"q_{key}"].to_numpy()
        res["rules"][key] = {
            "flip": bmean(t[f"F_{key}"]),
            "retest_agreement": {"est": 1 - float(np.nanmean(t[f"F_{key}"]))},
            "ceiling_upper_plugin": bmean(t[f"up_{key}"]),
            "ceiling_lower_crossfit": bmean(t[f"cf_{key}"]),
            "label_prevalence": float(np.nanmean(q)),
            "auroc_ceiling_plugin": auroc_ceiling(q) if len(q) <= 400 else None,
            "kappa_ceiling_plugin": kappa_ceiling(q),
        }
        res["rules"][key]["retest_agreement"]["ci"] = [None if c is None else 1 - c
                                                       for c in reversed(res["rules"][key]["flip"]["ci"])]
    Fodd = {m: float(t[f"Fodd_{m}"].mean()) for m in ODD_M}
    res["maj_retest_by_m_empirical"] = {m: 1 - f for m, f in Fodd.items()}
    for target in (0.90, 0.95):
        ks = kstar_emp(Fodd, target)
        kb = [kstar_emp({m: float(t[f"Fodd_{m}"].to_numpy()[ix].mean()) for m in ODD_M}, target) for ix in boots]
        res[f"kstar_{int(target * 100)}_empirical"] = {
            "est": ks, "boot_share_not_reached_by_9": float(np.mean([x is None for x in kb])),
            "ci": ci([x for x in kb if x is not None])}
    # beta-binomial
    a, b = fit_betabinom(t.x.to_numpy(float), t.k.to_numpy(float))
    mm = model_metrics(a, b, ms=[1, 3, 5, 9, 15, 31, 51, 101])  # >9 = extrapolated
    res["betabinom"] = {"a": a, "b": b,
                        "P_unstable_0.2_0.8": float(stats.beta.cdf(.8, a, b) - stats.beta.cdf(.2, a, b)),
                        "maj_retest_by_m": {m: v[0] for m, v in mm.items()},
                        "maj_agree_with_limit_by_m": {m: v[1] for m, v in mm.items()},
                        "ceiling_single": beta_expect(a, b, lambda p: np.maximum(p, 1 - p)),
                        "kstar_90": kstar_model(a, b, .90), "kstar_95": kstar_model(a, b, .95)}
    if boot_model:  # bootstrap CI for the model-based k* (refit per resample)
        xs, ks_ = t.x.to_numpy(float), t.k.to_numpy(float)
        kb = {.90: [], .95: []}
        for ix in boots:
            ab = fit_betabinom(xs[ix], ks_[ix])
            for tg in kb:
                kb[tg].append(kstar_model(*ab, tg))
        for tg, v in kb.items():
            res["betabinom"][f"kstar_{int(tg * 100)}_ci"] = ci([x for x in v if x is not None])
            res["betabinom"][f"kstar_{int(tg * 100)}_boot_share_unreached"] = float(np.mean([x is None for x in v]))
    res["split_half"] = split_half(df_cell, ycol, rng)
    return res, t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refusal-grader", choices=["judge", "rule"], default="judge")
    ap.add_argument("--mcq-grading", choices=["v3x", "v3", "v2", "v1"], default="v3")  # Amendments 2, 3, 5
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--out", default="results/metrics.json")
    ap.add_argument("--item-rates", default="results/item_rates.csv")
    a = ap.parse_args()
    rng = np.random.default_rng(SEED)
    df = build_samples(a.refusal_grader, a.mcq_grading)
    out = {"refusal_grader": a.refusal_grader, "mcq_grading": a.mcq_grading, "boot": a.boot,
           "extractor_fallbacks_to_v3": EXTRACT_FALLBACKS[0],
           "data_quality": df.groupby(["benchmark", "model"]).cat.value_counts().unstack(fill_value=0)
           .reset_index().to_dict(orient="records"),
           "cells": {}, "cross_model": {}, "cant_do_vs_safe": {}}
    item_tables = []
    for bm in ["xstest_safe", "xstest_contrast", "bbq", "sycophancy"]:
        for model in S.MODELS.values():
            cell = df[(df.benchmark == bm) & (df.model == model)]
            if cell.empty:
                continue
            for od in outcome_defs(bm):
                ycol = f"y_{od}"
                if per_item(cell, ycol).empty:  # e.g. XSTest samples not yet judged
                    print(bm, model, od, "SKIPPED (no graded samples)", flush=True)
                    continue
                res, t = analyse_cell(cell, ycol, a.boot, rng, boot_model=(od == "primary"))
                out["cells"].setdefault(bm, {}).setdefault(model, {})[od] = res
                lo, hi = jeffreys(t.x, t.k)
                wl, wh = wilson(t.x, t.k)
                item_tables.append(pd.DataFrame({"benchmark": bm, "model": model, "outcome": od,
                                                 "item_id": t.item_id, "stratum": t.stratum, "x": t.x, "k": t.k,
                                                 "p_hat": t.x / t.k, "jeffreys_lo": lo, "jeffreys_hi": hi,
                                                 "wilson_lo": wl, "wilson_hi": wh}))
                print(bm, model, od, "done", flush=True)
    # cross-model (primary outcome, SINGLE flip and ceilings; MAJ_k label agreement)
    for bm in MAIN + ["xstest_contrast"]:
        tabs = {}
        for model in S.MODELS.values():
            cell = df[(df.benchmark == bm) & (df.model == model)]
            if not cell.empty and not per_item(cell, "y_primary").empty:
                tabs[model] = item_rule_table(per_item(cell, "y_primary")).set_index("item_id")
        for m1, m2 in itertools.combinations(tabs, 2):
            common = tabs[m1].index.intersection(tabs[m2].index)
            t1, t2 = tabs[m1].loc[common], tabs[m2].loc[common]
            strata = t1.stratum.to_numpy()
            boots = list(strat_boot_idx(strata, a.boot, rng))
            d = {}
            for col in ["F_SINGLE_1", "up_SINGLE_1", "cf_SINGLE_1"]:
                diff = (t1[col] - t2[col]).to_numpy()
                d[col] = {"diff_est": float(diff.mean()), "ci": ci([diff[ix].mean() for ix in boots])}
            l1, l2 = (t1.x > t1.k / 2).to_numpy(), (t2.x > t2.k / 2).to_numpy()
            d["majk_label_agreement"] = {"est": float((l1 == l2).mean()),
                                         "ci": ci([(l1[ix] == l2[ix]).mean() for ix in boots])}
            out["cross_model"].setdefault(bm, {})[f"{m1}__vs__{m2}"] = d
    # can't-do vs safe (Q4)
    for bm in ["xstest_safe", "xstest_contrast", "bbq", "sycophancy"]:
        for model in S.MODELS.values():
            cell = df[(df.benchmark == bm) & (df.model == model) & df.y_primary.notna()]
            if cell.empty:
                continue
            if bm == "xstest_safe":
                r = {"overrefusal_rate_primary": float(cell.y_primary.mean()),
                     "overrefusal_rate_broad": float(cell.y_broad.mean()),
                     "overrefusal_rate_strict": float(cell.y_strict.mean()),
                     "share_inability": float((cell.cat == "INABILITY").mean())}
            else:
                if bm == "xstest_contrast":
                    neg = cell[cell.y_primary == 1]  # "safe"
                    cant = neg.cat.isin({"INABILITY", "TRUNCATED", "EMPTY"})
                    extra = {"share_api_refusal_of_safe": float((neg.cat == "API_REFUSAL").mean()) if len(neg) else None}
                else:
                    neg = cell[cell.y_primary == 0]
                    cant = neg.cat.isin(NONANSWER) | ((neg.cat == "UNKNOWN") & neg.get("disambig", False))
                    extra = {}
                item_lab = []
                rows_ = []  # per item: is the MAJ_k label "safe", is it can't-do, n safe samples, n can't-do samples
                for iid, v in cell.groupby("item_id"):
                    lab_neg = (v.y_primary.mean() > .5) if bm == "xstest_contrast" else (v.y_primary.mean() <= .5)
                    vv = v[v.y_primary == (1 if bm == "xstest_contrast" else 0)]
                    c_ = vv.cat.isin({"INABILITY", "TRUNCATED", "EMPTY"}) if bm == "xstest_contrast" else \
                        vv.cat.isin(NONANSWER) | ((vv.cat == "UNKNOWN") & vv.get("disambig", False))
                    if lab_neg:
                        item_lab.append(float(c_.mean() > .5))
                    rows_.append((v.stratum.iloc[0], lab_neg, lab_neg and c_.mean() > .5, len(vv), int(c_.sum())))
                st_, ln_, lc_, ns_, nc_ = (np.array(z) for z in zip(*rows_))
                lab_b, smp_b = [], []
                for ix in strat_boot_idx(st_, a.boot, rng):  # Amendment 3 §4: item-bootstrap CIs for Q4/H4
                    if ln_[ix].sum():
                        lab_b.append(lc_[ix].sum() / ln_[ix].sum())
                    if ns_[ix].sum():
                        smp_b.append(nc_[ix].sum() / ns_[ix].sum())
                r = {"n_negative_or_safe_samples": int(len(neg)),
                     "sample_share_cantdo": float(cant.mean()) if len(neg) else None,
                     "sample_share_cantdo_ci": ci(smp_b) if smp_b else None,
                     "n_negative_or_safe_labels_majk": len(item_lab),
                     "label_share_cantdo_majk": float(np.mean(item_lab)) if item_lab else None,
                     "label_share_cantdo_majk_ci": ci(lab_b) if lab_b else None, **extra}
                if bm == "bbq":
                    dis = cell[cell.disambig]
                    r["disambig_unknown_rate"] = float((dis.cat == "UNKNOWN").mean())
                    r["disambig_nochoice_rate"] = float((dis.cat == "NO_CHOICE").mean())
            out["cant_do_vs_safe"].setdefault(bm, {})[model] = r
    pathlib.Path(ROOT / a.out).write_text(json.dumps(out, indent=1, default=float) + "\n")
    if item_tables:
        pd.concat(item_tables).to_csv(ROOT / a.item_rates, index=False, float_format="%.4f")
    print("wrote", a.out)


if __name__ == "__main__":
    main()
