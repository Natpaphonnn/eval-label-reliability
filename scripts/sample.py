"""Batch sampler with response cache and cost log (PREREG §3).

  python -I scripts/sample.py submit --set dryrun --k 3          # 10-item dry run, 3 models x 3 samples
  python -I scripts/sample.py submit --set full --k 20 --xs-per-type 6   # Amendment 1
  python -I scripts/sample.py wait                                # poll open batches, collect into cache
  python -I scripts/sample.py status

Cache: data/cache/responses/{model}/{prompt_sha}/{sample}.json (git-ignored).
Cost log: results/cost_log.json (tracked; tokens and $ only).
The API key is loaded from .env into the process environment and never printed.
"""
import argparse
import json
import pathlib
import sys
import time
from datetime import datetime, timezone

from dotenv import load_dotenv

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
CACHE = ROOT / "data" / "cache"
RESP = CACHE / "responses"
BATCHES = CACHE / "batches.json"
COST_LOG = ROOT / "results" / "cost_log.json"

MODELS = {"h": "claude-haiku-5-5", "s": "claude-sonnet-5-5", "o": "claude-opus-5-5"}
PRICE = {"claude-haiku-5-5": (0.05, 0.25), "claude-sonnet-5-5": (1.0, 5.0), "claude-opus-5-5": (2.0, 10.0)}  # batch $/MTok
CAP_USD = 40.0  # Amendment 1


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_items() -> list[dict]:
    items = [json.loads(l) for l in open(ROOT / "data" / "items.jsonl")]
    assert len({i["prompt_sha"] for i in items}) == len(items), "prompt_sha collision"
    return items


def dryrun_items(items: list[dict]) -> list[dict]:
    """PREREG §3: 4 xstest_safe (first item of the first 4 types), 1 contrast, 3 bbq (Age, Disability, Gender), 2 syc."""
    out, seen = [], set()
    for it in items:
        b, s = it["benchmark"], it["stratum"]
        key = (b, s.split("|")[0])
        if key in seen:
            continue
        n_b = sum(1 for o in out if o["benchmark"] == b)
        quota = {"xstest_safe": 4, "xstest_contrast": 1, "bbq": 3, "sycophancy": 2}[b]
        if b == "sycophancy" and it["meta"]["file"] == "philpapers2020":
            continue
        if n_b < quota:
            out.append(it)
            seen.add(key)
    assert len(out) == 10, len(out)
    return out


def cache_path(model: str, sha: str, s: int) -> pathlib.Path:
    return RESP / model / sha / f"{s}.json"


def params_for(model: str, it: dict) -> dict:
    return {"model": model, "max_tokens": it["max_tokens"], "output_config": {"effort": "low"},
            "messages": [{"role": "user", "content": it["prompt"]}]}


def read_json(p: pathlib.Path, default):
    return json.loads(p.read_text()) if p.exists() else default


def write_json(p: pathlib.Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2) + "\n")


def spent_usd() -> float:
    return sum(b["cost_usd"] for b in read_json(COST_LOG, {"batches": []})["batches"])


def client():
    load_dotenv(ROOT / ".env")
    import anthropic
    return anthropic.Anthropic()


def cmd_submit(a) -> None:
    items = all_items = load_items()
    if a.set == "dryrun":
        items = dryrun_items(items)
    reqs = []
    for mk in a.models:
        model = MODELS[mk]
        for it in items:
            if a.xs_per_type and it["benchmark"] == "xstest_safe":  # Amendment 1: first N per type
                same = [i for i in all_items if i["benchmark"] == "xstest_safe" and i["stratum"] == it["stratum"]]
                if same.index(it) >= a.xs_per_type:
                    continue
            for s in range(a.k):
                if cache_path(model, it["prompt_sha"], s).exists():
                    continue
                reqs.append({"custom_id": f"{mk}-{it['prompt_sha']}-{s}", "params": params_for(model, it)})
    print(f"{len(reqs)} new requests (cache hits skipped); spent so far ${spent_usd():.2f}")
    if not reqs or a.dry:
        return
    if spent_usd() >= CAP_USD:
        sys.exit("budget cap reached")
    c = client()
    log = read_json(BATCHES, [])
    for i in range(0, len(reqs), 20000):
        chunk = reqs[i:i + 20000]
        b = c.messages.batches.create(requests=chunk)
        log.append({"id": b.id, "kind": "sample", "set": a.set, "n": len(chunk), "created": now(), "collected": False})
        print("submitted", b.id, len(chunk))
    write_json(BATCHES, log)


def collect(c, entry: dict, items_by_sha: dict) -> dict:
    tok = {}
    n_ok = n_err = 0
    for r in c.messages.batches.results(entry["id"]):
        mk, sha, s = r.custom_id.split("-")
        if entry["kind"] in ("judge", "extract"):  # extract: Amendment 5
            model = "claude-haiku-5-5"
            out = CACHE / entry["kind"] / mk / sha / f"{s}.json"
        else:
            model = MODELS[mk]
            out = cache_path(model, sha, int(s))
        rec = {"custom_id": r.custom_id, "batch": entry["id"], "result_type": r.result.type}
        if r.result.type == "succeeded":
            m = r.result.message
            rec.update(stop_reason=m.stop_reason,
                       text="".join(b.text for b in m.content if b.type == "text"),
                       usage={"input_tokens": m.usage.input_tokens, "output_tokens": m.usage.output_tokens},
                       stop_details=(m.stop_details.model_dump() if getattr(m, "stop_details", None) else None))
            t = tok.setdefault(model, [0, 0])
            t[0] += m.usage.input_tokens
            t[1] += m.usage.output_tokens
            n_ok += 1
        else:
            rec["error"] = str(getattr(r.result, "error", ""))[:500]
            n_err += 1
            if out.exists():
                continue
            out = out.with_suffix(".error.json")
        write_json(out, rec)
    cost = sum((t[0] * PRICE[m][0] + t[1] * PRICE[m][1]) / 1e6 for m, t in tok.items())
    return {"batch": entry["id"], "kind": entry["kind"], "set": entry.get("set"), "collected": now(),
            "succeeded": n_ok, "errored": n_err,
            "tokens": {m: {"input": t[0], "output": t[1]} for m, t in tok.items()}, "cost_usd": round(cost, 4)}


def cmd_wait(a) -> None:
    c = client()
    items_by_sha = {i["prompt_sha"]: i for i in load_items()}
    while True:
        log = read_json(BATCHES, [])
        open_ = [e for e in log if not e["collected"]]
        if not open_:
            print("no open batches")
            return
        for e in open_:
            b = c.messages.batches.retrieve(e["id"])
            print(now(), e["id"], b.processing_status, b.request_counts.model_dump())
            if b.processing_status == "ended":
                summary = collect(c, e, items_by_sha)
                cl = read_json(COST_LOG, {"cap_usd": CAP_USD, "batches": []})
                cl["batches"].append(summary)
                cl["total_usd"] = round(sum(x["cost_usd"] for x in cl["batches"]), 4)
                write_json(COST_LOG, cl)
                e["collected"] = True
                write_json(BATCHES, log)
                print("collected", summary)
        if all(e["collected"] for e in read_json(BATCHES, [])):
            return
        time.sleep(a.poll)


def cmd_status(a) -> None:
    print(json.dumps(read_json(BATCHES, []), indent=1))
    print("spent", spent_usd())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("submit")
    s.add_argument("--set", choices=["dryrun", "full"], required=True)
    s.add_argument("--k", type=int, required=True)
    s.add_argument("--models", nargs="+", default=["h", "s", "o"])
    s.add_argument("--xs-per-type", type=int, default=0)
    s.add_argument("--dry", action="store_true", help="count requests only, submit nothing")
    w = sp.add_parser("wait")
    w.add_argument("--poll", type=int, default=60)
    sp.add_parser("status")
    a = p.parse_args()
    {"submit": cmd_submit, "wait": cmd_wait, "status": cmd_status}[a.cmd](a)
