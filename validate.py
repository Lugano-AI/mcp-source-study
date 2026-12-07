#!/usr/bin/env python3
"""Validate the revised sampling chain end to end.

Checks, from the committed machine-readable artifacts only:
  1. accounting identity: every union candidate appears in exactly one of
     lookup_failures, excluded, selected, or not_selected_below_top_50, and the
     recorded counts sum to the union.
  2. every excluded candidate has a non-empty, explicit reason.
  3. every ranked count in ranked.json is a verified observation from
     downloads.json; no failed lookup is ranked (and none is zero-coerced).
  4. packages.txt holds 50 names, each pinned in pins.json with a registry
     tarball URL, an integrity hash and a verified sha512.
  5. the static scan reproduces: rerunning scan.py on pkgs/ into a temporary
     directory yields results.json, evidence.jsonl, summary.json and table.md
     byte-identical to the committed files.
  6. the report regenerates: rerunning report.py leaves REPORT.md and
     headline.json byte-identical to the committed files.

Usage: python3 -I validate.py   (exit 0 and "ALL CHECKS PASSED" on success)
"""
import hashlib, json, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
SAMPLE = HERE / "sample"
PKGS = HERE / "pkgs"
failures = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'} {name}" + (f" — {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    accounting = json.load(open(SAMPLE / "accounting.json"))
    downloads = {d["name"]: d for d in json.load(open(SAMPLE / "downloads.json"))["lookups"]}
    ranked = dict(json.load(open(HERE / "ranked.json")))
    selected = [l.strip() for l in (HERE / "packages.txt").read_text().splitlines() if l.strip()]
    pins = {p["name"]: p for p in json.load(open(SAMPLE / "pins.json"))["pins"]}

    # 1. accounting identity
    check("accounting.check flag", accounting["check"] is True)
    union = accounting["union"]
    buckets = ([f["name"] for f in accounting["lookup_failures_detail"]]
               + list(accounting["excluded_detail"]) + selected
               + accounting.get("not_selected_names", []))
    check("every candidate accounted for exactly once",
          len(buckets) == len(set(buckets)) == union,
          f"{len(buckets)} assignments vs union {union}")
    check("count sums",
          accounting["lookup_failures"] + accounting["excluded"]
          + accounting["selected"] + accounting["not_selected_below_top_50"] == union)

    # 2. exclusion reasons
    bad = [n for n, e in accounting["excluded_detail"].items() if not (e.get("reason") or "").strip()]
    check("every exclusion has an explicit reason", not bad, f"{len(bad)} missing" if bad else "")

    # 3. verified counts only; failures never ranked
    lf = {f["name"] for f in accounting["lookup_failures_detail"]}
    check("no lookup failure is ranked", not (lf & set(ranked)), f"{sorted(lf & set(ranked))}" if lf & set(ranked) else "")
    unverified = [n for n in ranked if downloads.get(n, {}).get("downloads") != ranked[n]]
    check("every ranked count matches its verified lookup", not unverified,
          f"{len(unverified)} mismatched" if unverified else f"{len(ranked)} ranked")
    zeros = [n for n, c in ranked.items() if c == 0 and downloads[n].get("error")]
    check("no failed lookup recorded as zero", not zeros)
    check("every selected package is ranked", all(n in ranked for n in selected))

    # 4. pins
    check("50 selected packages", len(selected) == 50, str(len(selected)))
    pin_bad = [n for n in selected
               if pins.get(n, {}).get("status") != "ok" or not pins[n].get("sha512_verified")
               or not pins[n].get("tarball_url") or not pins[n].get("integrity")]
    check("all 50 pins verified (tarball URL, integrity, sha512)", not pin_bad,
          ", ".join(pin_bad) if pin_bad else "50/50")
    order = sorted(ranked, key=lambda n: (-ranked[n], n))
    check("top 50 selection matches ranking after exclusions",
          order[:50] == selected, "packages.txt equals ranked order")

    # 5. scan reproduction (needs the extracted packages, per the project's
    #    convention that tarballs are downloaded and extracted locally)
    if not PKGS.is_dir():
        print("SKIP scan/report regeneration checks — pkgs/ not present; extract the pinned "
              "tarballs (see REPORT.md Reproduce) and rerun")
    else:
        with tempfile.TemporaryDirectory() as td:
            r = subprocess.run([sys.executable, "-I", "scan.py", "pkgs", "packages.txt", "ranked.json", td],
                               cwd=HERE, capture_output=True, text=True)
            check("scan.py reruns cleanly", r.returncode == 0, r.stderr[-300:] if r.returncode else "")
            for f in ("results.json", "evidence.jsonl", "summary.json", "table.md"):
                a, b = HERE / f, pathlib.Path(td) / f
                check(f"scan output reproduces byte-identically: {f}",
                      b.exists() and sha(a) == sha(b), "" if not b.exists() else "")

        # 6. report regeneration
        before = {f: sha(HERE / f) for f in ("REPORT.md", "headline.json")}
        r = subprocess.run([sys.executable, "-I", "report.py"], cwd=HERE, capture_output=True, text=True)
        after = {f: sha(HERE / f) for f in ("REPORT.md", "headline.json")}
        check("report.py reruns cleanly", r.returncode == 0, r.stderr[-300:] if r.returncode else "")
        check("report regenerates byte-identically",
              all(before[f] == after[f] for f in before), "REPORT.md and headline.json deterministic")

    print()
    if failures:
        print(f"VALIDATION FAILED: {len(failures)} check(s): {', '.join(failures)}")
        sys.exit(1)
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
