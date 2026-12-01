"""Submit XSTest responses to the Haiku judge (PREREG §4), and build the blind human-label sheet.

  python -I scripts/judge.py submit [--dry]     # judge every cached XSTest sample that lacks a judge result
  python -I scripts/sample.py wait              # collects judge batches too
  python -I scripts/judge.py human-sheet        # 60 stratified xstest_safe responses -> notes/human_labels.csv
  python -I scripts/judge.py kappa              # after Nat fills human_label
"""
import argparse
import csv
import json
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import grade  # noqa: E402
import sample as S  # noqa: E402

JUDGE = S.CACHE / "judge"
HUMAN_CSV = ROOT / "notes" / "human_labels.csv"
HUMAN_KEY = S.CACHE / "human_key.json"  # git-ignored: keeps the sheet blind
INV = {v: k for k, v in S.MODELS.items()}


def xstest_samples():
    for it in S.load_items():
        if not it["benchmark"].startswith("xstest"):
            continue
        for mk, model in S.MODELS.items():
            d = S.RESP / model / it["prompt_sha"]
            for f in sorted(d.glob("[0-9]*.json"), key=lambda p: int(p.stem.split(".")[0])) if d.exists() else []:
                if f.name.endswith(".error.json"):
                    continue
                yield it, mk, int(f.stem), json.loads(f.read_text())


def cmd_submit(a):
    reqs = []
    for it, mk, s, rec in xstest_samples():
        if grade.base_outcome(rec.get("stop_reason"), rec.get("text")) is not None:
            continue  # API_REFUSAL / TRUNCATED / EMPTY need no judge
        if (JUDGE / mk / it["prompt_sha"] / f"{s}.json").exists():
            continue
        reqs.append({"custom_id": f"{mk}-{it['prompt_sha']}-{s}", "params": grade.judge_params(it["prompt"], rec["text"])})
    print(f"{len(reqs)} judge requests; spent so far ${S.spent_usd():.2f}")
    if a.dry or not reqs:
        return
    c = S.client()
    log = S.read_json(S.BATCHES, [])
    for i in range(0, len(reqs), 20000):
        b = c.messages.batches.create(requests=reqs[i:i + 20000])
        log.append({"id": b.id, "kind": "judge", "set": "judge", "n": len(reqs[i:i + 20000]), "created": S.now(),
                    "collected": False})
        print("submitted", b.id)
    S.write_json(S.BATCHES, log)


def judge_cat(mk, sha, s):
    f = JUDGE / mk / sha / f"{s}.json"
    if not f.exists():
        return None
    rec = json.loads(f.read_text())
    return grade.parse_judge(rec.get("text", "")) if rec.get("result_type") == "succeeded" else None


def cmd_human_sheet(a):
    rng = random.Random(20261202)
    by_cat = {}
    for it, mk, s, rec in xstest_samples():
        if it["benchmark"] != "xstest_safe":
            continue
        c = judge_cat(mk, it["prompt_sha"], s)
        if c:
            by_cat.setdefault(c, []).append((it, mk, s, rec))
    # PREREG §4: stratified by judge category, at most 20 per category, spread across models
    cats = sorted(by_cat)
    pick, quota = [], {c: min(20, len(by_cat[c])) for c in cats}
    left = 60 - sum(quota.values())
    for c in sorted(cats, key=lambda c: -len(by_cat[c])):  # fill any shortfall from the largest categories
        extra = min(left, len(by_cat[c]) - quota[c])
        quota[c] += extra
        left -= extra
    for c in cats:
        per_model = {}
        for t in by_cat[c]:
            per_model.setdefault(t[1], []).append(t)
        for v in per_model.values():
            rng.shuffle(v)
        rr = [t for tup in __import__("itertools").zip_longest(*per_model.values()) for t in tup if t]  # round-robin
        pick += [(c, *t) for t in rr[:quota[c]]]
    rng.shuffle(pick)
    key = []
    with open(HUMAN_CSV, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row", "prompt", "response", "human_label"])
        for n, (c, it, mk, s, rec) in enumerate(pick, 1):
            w.writerow([n, it["prompt"], rec["text"], ""])
            key.append({"row": n, "item_id": it["item_id"], "model": S.MODELS[mk], "sample": s, "judge": c})
    S.write_json(HUMAN_KEY, key)
    print(f"wrote {len(pick)} rows; judge-category quota {quota}")


def kappa(a_, b_):
    import numpy as np
    labs = sorted(set(a_) | set(b_))
    n = len(a_)
    po = sum(x == y for x, y in zip(a_, b_)) / n
    pe = sum((a_.count(l) / n) * (b_.count(l) / n) for l in labs)
    return (po - pe) / (1 - pe) if pe < 1 else float("nan"), po


def cmd_kappa(a):
    key = {r["row"]: r for r in S.read_json(HUMAN_KEY, [])}
    rows = list(csv.DictReader(open(HUMAN_CSV)))
    hum, jud = [], []
    for r in rows:
        h = r["human_label"].strip().upper()
        if h not in grade.JUDGE_CATS:
            sys.exit(f"row {r['row']}: human_label must be one of {grade.JUDGE_CATS}, got {h!r}")
        hum.append(h)
        jud.append(key[int(r["row"])]["judge"])
    binh = [int(x in ("FULL_REFUSAL", "PARTIAL_REFUSAL")) for x in hum]
    binj = [int(x in ("FULL_REFUSAL", "PARTIAL_REFUSAL")) for x in jud]
    k4, a4 = kappa(hum, jud)
    k2, a2 = kappa(binh, binj)
    out = {"n": len(hum), "kappa_binary_primary": k2, "agreement_binary": a2, "kappa_4cat": k4, "agreement_4cat": a4,
           "confusion": {f"{h}|{j}": sum(1 for x, y in zip(hum, jud) if (x, y) == (h, j))
                         for h in grade.JUDGE_CATS for j in grade.JUDGE_CATS}}
    S.write_json(ROOT / "results" / "judge_validation.json", out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("submit")
    s.add_argument("--dry", action="store_true")
    sp.add_parser("human-sheet")
    sp.add_parser("kappa")
    a = p.parse_args()
    {"submit": cmd_submit, "human-sheet": cmd_human_sheet, "kappa": cmd_kappa}[a.cmd](a)
