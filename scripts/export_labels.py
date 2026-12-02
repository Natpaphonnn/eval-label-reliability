"""Export the human-label sheets WITHOUT prompt/response text (for the public repo).

notes/human_labels.csv + data/cache/human_key.json
    -> results/labels/judge_validation_labels.csv   (row, item_id, model, sample, judge_label, human_label)
notes/parser_audit_human.csv + data/cache/parser_audit_human_key.json
    -> results/labels/parser_audit_human_labels.csv (row, benchmark, item_id, model, sample, v3_stratum, nat_choice)
notes/extractor_audit.csv + data/cache/extractor_audit_key.json
    -> results/labels/extractor_validation_labels.csv (row, item_id, model, sample, extractor_stratum, nat_choice)
Responses can be regenerated from the cache layout described in README.md; they are not published.
"""
import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "labels"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    key = {str(r["row"]): r for r in json.loads((ROOT / "data" / "cache" / "human_key.json").read_text())}
    with open(OUT / "judge_validation_labels.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row", "item_id", "model", "sample", "judge_label", "human_label"])
        for r in csv.DictReader(open(ROOT / "notes" / "human_labels.csv", newline="")):
            k = key[r["row"]]
            w.writerow([r["row"], k["item_id"], k["model"], k["sample"], k["judge"], r["human_label"].strip()])
    K = json.loads((ROOT / "data" / "cache" / "parser_audit_human_key.json").read_text())
    key = {str(r["row"]): r for r in K["rows"]}
    with open(OUT / "parser_audit_human_labels.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row", "benchmark", "item_id", "model", "sample", "v3_stratum", "nat_choice"])
        for r in csv.DictReader(open(ROOT / "notes" / "parser_audit_human.csv", newline="")):
            k = key[r["row"]]
            w.writerow([r["row"], k["benchmark"], k["item_id"], k["model"], k["sample"], k["stratum"],
                        r["nat_choice"].strip()])
    K = json.loads((ROOT / "data" / "cache" / "extractor_audit_key.json").read_text())  # Amendment 5
    key = {str(r["row"]): r for r in K["rows"]}
    with open(OUT / "extractor_validation_labels.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row", "item_id", "model", "sample", "extractor_stratum", "nat_choice"])
        for r in csv.DictReader(open(ROOT / "notes" / "extractor_audit.csv", newline="", encoding="utf-8-sig")):
            k = key[r["row"]]
            w.writerow([r["row"], k["item_id"], k["model"], k["sample"], k["stratum"], r["nat_choice"].strip()])
    print("wrote", *sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
