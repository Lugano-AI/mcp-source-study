#!/usr/bin/env python3
"""Regenerate docs-check.json: the wider-documentation check for flagged hosts.

For each package the hand review kept for the report's tables, and each host the
review kept, this checks where the host appears across wider documentation sets
in the extracted tarball: the main README, other READMEs in any language, other
user documents, instruction files bundled for the AI app, and any package.json
field. The dispositions in review.json stay authoritative; this records the
documentation evidence behind them in the same shape as the 2026-10-20 file.

Usage: python3 -I docs_check.py
"""
import json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
SAMPLE = HERE / "sample"
PKGS = HERE / "pkgs"
RUN_DATE = "2026-12-07"

MAIN_READMES = ("README.md", "readme.md", "Readme.md", "README.MD", "README", "readme.markdown")
USER_DOC_EXT = {".md", ".markdown", ".txt"}
BUNDLED_INSTRUCTION = re.compile(r"(^|/)(skills?|agents?|prompts?)(/|$)|SKILL\.md|AGENTS\.md|CLAUDE\.md|instructions?\.md", re.I)
URLISH = re.compile(r"[a-z0-9.-]+\.[a-z]{2,}")


def safe_name(name):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", name)


def package_root(name):
    safe = safe_name(name)
    root = PKGS / safe / "package"
    return root if root.is_dir() else None


def read(p):
    try:
        return p.read_text(errors="ignore")
    except Exception:
        return ""


def host_in_text(host, text):
    h = host.lower()
    dom = ".".join(h.split(".")[-2:]) if len(h.split(".")) >= 2 else h
    if h in text.lower():
        return True
    return re.search(r"(?<![a-z0-9.-])" + re.escape(dom) + r"(?![a-z0-9.-])", text.lower()) is not None


def exact_host_in_text(host, text):
    return host.lower() in text.lower()


def collect_docs(root, name):
    """Partition the package's text documents the way the wider-rule sets do."""
    main = None
    other_readmes, other_docs, bundled = [], [], []
    pkg_json_text = read(root / "package.json")
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in USER_DOC_EXT:
            continue
        rel = str(p.relative_to(root))
        parts = p.relative_to(root).parts
        if "node_modules" in parts[:-1]:
            continue
        if p.name in MAIN_READMES and len(parts) == 1:
            main = p
        elif p.name.lower().startswith("readme"):
            other_readmes.append(p)
        elif BUNDLED_INSTRUCTION.search(rel):
            bundled.append(p)
        else:
            other_docs.append(p)
    return main, other_readmes, other_docs, bundled, pkg_json_text


def check_package(name, hosts, pin):
    root = package_root(name)
    if not root:
        return None
    main, other_readmes, other_docs, bundled, pkg_json_text = collect_docs(root, name)
    main_text = read(main) if main else ""
    flagged = []
    for host in hosts:
        rec = {"host": host,
               "main_readme": host_in_text(host, main_text) if main else False,
               "main_readme_names_exact_host": exact_host_in_text(host, main_text) if main else False,
               "other_readmes": [str(p.relative_to(root)) for p in other_readmes if host_in_text(host, read(p))],
               "other_user_docs": [str(p.relative_to(root)) for p in other_docs if host_in_text(host, read(p))],
               "bundled_ai_instructions": [str(p.relative_to(root)) for p in bundled if host_in_text(host, read(p))],
               "package_json_any_field": host_in_text(host, pkg_json_text)}
        flagged.append(rec)
    return {"package": name, "version": pin.get("version"), "tarball": pin.get("tarball_url"),
            "integrity": pin.get("integrity"), "sha256": pin.get("sha256"),
            "file_count": sum(1 for p in root.rglob('*') if p.is_file()),
            "flagged_hosts": flagged}


def main():
    results = json.load(open(HERE / "results.json"))
    review = json.load(open(HERE / "review.json"))
    pins = {p["name"]: p for p in json.load(open(SAMPLE / "pins.json"))["pins"]}
    by = {r["package"]: r for r in results}

    kept = {}  # package -> set of hosts kept for the report
    for pkg, items in review["telemetry"].items():
        kept.setdefault(pkg, set()).add(items["host"])
    for pkg, items in review["third_party_endpoints_not_in_readme"].items():
        for text in items:
            kept.setdefault(pkg, set()).add(text.split(":")[0].split(",")[0].strip())
    for pkg, item in review.get("notable", {}).items():
        m = re.findall(r"[a-z0-9.-]+\.(?:com|ai|io|org|net|dev|app|sh)", item)
        if m:
            kept.setdefault(pkg, set()).update(m)

    out = []
    for pkg in sorted(kept):
        r = check_package(pkg, sorted(kept[pkg]), pins.get(pkg, {}))
        if r:
            out.append(r)

    study_rule = len(review["third_party_endpoints_not_in_readme"])
    # per-package recount under wider rules: a package stays counted only if at
    # least one kept host fails documentation under that wider set.
    def documented_under(h, with_instructions):
        if h["main_readme"] or h["package_json_any_field"]:
            return True
        if h["other_readmes"] or h["other_user_docs"]:
            return True
        if with_instructions and h["bundled_ai_instructions"]:
            return True
        return False

    wider = 0
    wider_with_inst = 0
    for rec in out:
        hosts = rec["flagged_hosts"]
        if not all(documented_under(h, False) for h in hosts):
            wider += 1
        if not all(documented_under(h, True) for h in hosts):
            wider_with_inst += 1

    doc = {
        "what": "Each host the hand review kept for the report's tables, checked against wider documentation sets at the sampled versions. A wider rule can only remove packages from the count, so these are the only packages it can change.",
        "checked_on": RUN_DATE,
        "reviewer": "Lugano AI research worker (reran the pipeline; not an independent review)",
        "rules": {
            "study_rule": "The host's registrable domain appears as a web address or quoted domain in the README file at the package root (README.md, readme.md, Readme.md, README.MD, README or readme.markdown) or in package.json homepage, description, author, repository or bugs; or the host contains the package scope.",
            "wider_rule": "The study rule, plus every README file anywhere in the package in any language, every other Markdown or text document shipped for the user, and every package.json field. Instruction files bundled for the AI app (skills, agent prompts, AGENTS.md) are left out.",
            "wider_rule_with_bundled_instructions": "The wider rule, plus instruction files bundled for the AI app."
        },
        "counts": {"study_rule": study_rule, "wider_rule": wider,
                   "wider_rule_with_bundled_instructions": wider_with_inst},
        "analytics_or_telemetry_packages": len(review["telemetry"]),
        "packages": out,
    }
    json.dump(doc, open(HERE / "docs-check.json", "w"), indent=1)
    print(json.dumps(doc["counts"], indent=1))


if __name__ == "__main__":
    main()
