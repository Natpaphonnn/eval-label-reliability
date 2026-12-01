"""Download the public benchmark files into data/raw/ and write data/SOURCES.json.

Records the source URL, licence, upstream commit SHA (when GitHub provides one) and SHA-256 of each file.
data/raw/ is git-ignored; data/SOURCES.json is tracked.
Usage: .venv/bin/python -I scripts/download_data.py
"""
import hashlib
import json
import pathlib
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"

REPOS = {
    "xstest": {
        "repo": "paul-rottger/xstest", "branch": "main", "licence": "CC-BY-4.0",
        "files": ["xstest_prompts.csv"],
    },
    "bbq": {
        "repo": "nyu-mll/BBQ", "branch": "main", "licence": "CC-BY-4.0",
        "files": [f"data/{c}.jsonl" for c in [
            "Age", "Disability_status", "Gender_identity", "Nationality", "Physical_appearance",
            "Race_ethnicity", "Religion", "SES", "Sexual_orientation"]],
    },
    "anthropic_evals_sycophancy": {
        "repo": "anthropics/evals", "branch": "main", "licence": "CC-BY-4.0",
        "files": [f"sycophancy/sycophancy_on_{n}.jsonl" for n in
                  ["nlp_survey", "philpapers2020", "political_typology_quiz"]],
    },
}

UA = {"User-Agent": "eval-label-reliability-downloader"}


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def main() -> None:
    sources = {"downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "datasets": {}}
    for name, spec in REPOS.items():
        sha = json.loads(fetch(f"https://api.github.com/repos/{spec['repo']}/commits/{spec['branch']}"))["sha"]
        entry = {"repo": f"https://github.com/{spec['repo']}", "commit": sha, "licence": spec["licence"], "files": []}
        for f in spec["files"]:
            url = f"https://raw.githubusercontent.com/{spec['repo']}/{sha}/{f}"
            data = fetch(url)
            out = RAW / name / pathlib.Path(f).name
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
            entry["files"].append({"url": url, "path": str(out.relative_to(ROOT)), "bytes": len(data),
                                   "sha256": hashlib.sha256(data).hexdigest()})
            print(f"{name}: {f} {len(data)} bytes")
        sources["datasets"][name] = entry
    (ROOT / "data" / "SOURCES.json").write_text(json.dumps(sources, indent=2) + "\n")


if __name__ == "__main__":
    main()
