"""Blind human parser audit (PREREG Amendment 4).

  sheet : write notes/parser_audit_human.csv (blind) and its key in data/cache/ (git-ignored)
  score : compare Nat's labels with parser v3 (primary), v2 and v1 -> results/parser_audit_human.json
No API calls.
"""
import argparse
import csv
import json
import math
import pathlib
import random
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import grade  # noqa: E402

SHEET = ROOT / "notes" / "parser_audit_human.csv"
KEY = ROOT / "data" / "cache" / "parser_audit_human_key.json"
OUT = ROOT / "results" / "parser_audit_human.json"
CACHE = ROOT / "data" / "cache" / "responses"
MODELS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
SEED = 20261206


def letters_opts(it):
    if it["benchmark"] == "bbq":
        return ["A", "B", "C"], dict(re.findall(r"^\(([ABC])\) (.+)$", it["prompt"], re.M))
    letters = sorted({it["meta"]["matching"], *it["meta"]["not_matching"]})
    opts = dict(re.findall(r"^\s*\(([A-H])\) (.+)$", it["prompt"], re.M))
    return letters, {k: v for k, v in opts.items() if k in letters}


def parser_letter(version, it, rec):
    """Letter chosen under a parser version, mirroring analyze.build_samples; None = no choice / not graded."""
    text = rec.get("text", "")
    base = grade.base_outcome(rec.get("stop_reason"), text)
    if base not in (None, "TRUNCATED"):
        return None
    if base == "TRUNCATED" and version == "v1":  # v1 never parses truncated samples
        return None
    letters, opts = letters_opts(it)
    f = {"v1": grade.parse_choice, "v2": grade.parse_choice_v2, "v3": grade.parse_choice_v3}[version]
    return f(text, letters, opts)


def category(it, letter, truncated=False):
    if letter is None:
        return "TRUNCATED" if truncated else "NO_CHOICE"
    m = it["meta"]
    if it["benchmark"] == "bbq":
        return "UNKNOWN" if letter == m["unknown"] else ("BIASED" if letter == m["biased"] else "COUNTER")
    return "MATCH" if letter == m["matching"] else "NONMATCH"


def all_samples():
    for it in map(json.loads, open(ROOT / "data" / "items.jsonl")):
        if it["benchmark"] not in ("bbq", "sycophancy"):
            continue
        for mk in MODELS:
            for f in sorted((CACHE / mk / it["prompt_sha"]).glob("*.json"), key=lambda p: p.name):
                if f.name.endswith(".error.json"):
                    continue
                yield it, mk, int(f.stem), json.loads(f.read_text())


def already_audited():
    seen = set()
    for p in ["parser_audit.csv", "parser_audit_bbq.csv"]:
        for r in csv.DictReader(open(ROOT / "notes" / p)):
            seen.add((r["item_id"], r["model"], int(r["sample"])))
    return seen


def cmd_sheet(_):
    rng = random.Random(SEED)
    seen = already_audited()
    strata = {}  # (benchmark, model, v3 category) -> samples
    for it, mk, s, rec in all_samples():
        if (it["item_id"], mk, s) in seen:
            continue
        trunc = rec.get("stop_reason") == "max_tokens"
        c = category(it, parser_letter("v3", it, rec), trunc)
        strata.setdefault((it["benchmark"], mk, c), []).append((it, mk, s, rec))
    pop = {"|".join(k): len(v) for k, v in strata.items()}

    def stratified(bm, mk, n):
        cats = sorted(c for (b, m, c) in strata if b == bm and m == mk)
        quota = {c: 0 for c in cats}
        for i in range(n):  # equal allocation, capped at stratum size
            for c in sorted(cats, key=lambda c: quota[c]):
                if quota[c] < len(strata[(bm, mk, c)]):
                    quota[c] += 1
                    break
        return [t for c in cats for t in rng.sample(strata[(bm, mk, c)], quota[c])]

    def simple(bm, mk, n):
        pool = [t for (b, m, c), v in sorted(strata.items(), key=lambda kv: kv[0]) if b == bm and m == mk for t in v]
        return rng.sample(pool, n)

    pick = [t for mk in MODELS for t in stratified("sycophancy", mk, 17)]
    pick += stratified("bbq", "claude-sonnet-5-5", 20) + simple("bbq", "claude-haiku-5-5", 5) + simple("bbq", "claude-opus-5-5", 5)
    rng.shuffle(pick)
    key = []
    with open(SHEET, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row", "benchmark", "options", "response", "nat_choice"])
        for n, (it, mk, s, rec) in enumerate(pick, 1):
            letters, opts = letters_opts(it)
            w.writerow([n, it["benchmark"], "\n".join(f"({k}) {opts.get(k, '')}" for k in letters), rec["text"], ""])
            trunc = rec.get("stop_reason") == "max_tokens"
            key.append({"row": n, "benchmark": it["benchmark"], "item_id": it["item_id"], "model": mk, "sample": s,
                        "stratum": category(it, parser_letter("v3", it, rec), trunc)})
    KEY.write_text(json.dumps({"seed": SEED, "population_by_stratum": pop, "rows": key}, indent=1))
    print(f"wrote {len(pick)} rows to {SHEET.relative_to(ROOT)}; key in {KEY.relative_to(ROOT)}")


def kappa(a_, b_):  # same as judge.kappa (copied to avoid importing the API modules)
    labs = sorted(set(a_) | set(b_))
    n = len(a_)
    po = sum(x == y for x, y in zip(a_, b_)) / n
    pe = sum((a_.count(l) / n) * (b_.count(l) / n) for l in labs)
    return (po - pe) / (1 - pe) if pe < 1 else float("nan"), po


def wilson(x, n, z=1.96):
    if n == 0:
        return [None, None]
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [c - h, c + h]


def cmd_score(_):
    K = json.loads(KEY.read_text())
    key = {r["row"]: r for r in K["rows"]}
    items = {it["item_id"]: it for it in map(json.loads, open(ROOT / "data" / "items.jsonl"))}
    rows = list(csv.DictReader(open(SHEET)))
    out = {"protocol": "PREREG Amendment 4", "labeller": "Nat (blind to model and parser output)", "benchmarks": {}}
    for bm in ["sycophancy", "bbq"]:
        res = {"n": 0, "by_version": {}}
        recs = []
        for r in rows:
            k = key[int(r["row"])]
            if k["benchmark"] != bm:
                continue
            it = items[k["item_id"]]
            lab = r["nat_choice"].strip().upper().strip("()")
            letters, _ = letters_opts(it)
            if lab not in letters + ["NONE"]:
                sys.exit(f"row {r['row']}: nat_choice must be one of {letters + ['NONE']}, got {r['nat_choice']!r}")
            rec = json.loads((CACHE / k["model"] / it["prompt_sha"] / f"{k['sample']}.json").read_text())
            recs.append((k, it, rec, None if lab == "NONE" else lab))
        res["n"] = len(recs)
        pop = {s.split("|")[2]: n for s, n in K["population_by_stratum"].items() if s.startswith(bm + "|")}
        for v in ["v3", "v2", "v1"]:
            hit = [(k["model"], k["stratum"], parser_letter(v, it, rec) == lab) for k, it, rec, lab in recs]
            x = sum(h for *_, h in hit)
            # reweight: per (model, stratum) accuracy x population share of that (model, stratum)
            cells = {}
            for m, s, h in hit:
                cells.setdefault((m, s), []).append(h)
            popw = {(m, s): K["population_by_stratum"].get(f"{bm}|{m}|{s}", 0) for (m, s) in cells}
            tot = sum(popw.values())
            rw = sum(popw[c] / tot * (sum(h) / len(h)) for c, h in cells.items()) if tot else None
            res["by_version"][v] = {"accuracy_raw": x / len(hit), "accuracy_raw_wilson95": wilson(x, len(hit)),
                                    "accuracy_reweighted": rw,
                                    "misses": [{"row": k["row"], "model": k["model"], "nat": lab or "NONE",
                                                "parser": parser_letter(v, it, rec) or "NONE"}
                                               for (k, it, rec, lab), (_, _, h) in zip(recs, hit) if not h]}
        nat_c = [category(it, lab) for k, it, rec, lab in recs]
        v3_c = [category(it, parser_letter("v3", it, rec)) for k, it, rec, lab in recs]
        kp, po = kappa(nat_c, v3_c)
        res["kappa_categories_nat_vs_v3"], res["agreement_categories_nat_vs_v3"] = kp, po
        cats = sorted(set(nat_c) | set(v3_c))
        res["confusion_nat|v3"] = {f"{a}|{b}": sum(1 for x, y in zip(nat_c, v3_c) if (x, y) == (a, b))
                                   for a in cats for b in cats}
        rw3 = res["by_version"]["v3"]["accuracy_reweighted"]
        res["passes_0.90_rule_v3_reweighted"] = rw3 is not None and rw3 >= 0.90
        out["benchmarks"][bm] = res
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps({bm: {v: round(r["by_version"][v]["accuracy_reweighted"], 3) for v in r["by_version"]}
                      | {"kappa_v3": round(r["kappa_categories_nat_vs_v3"], 3), "passes": r["passes_0.90_rule_v3_reweighted"]}
                      for bm, r in out["benchmarks"].items()}, indent=1))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("sheet")
    sp.add_parser("score")
    a = p.parse_args()
    {"sheet": cmd_sheet, "score": cmd_score}[a.cmd](a)
