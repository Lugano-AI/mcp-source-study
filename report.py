#!/usr/bin/env python3
"""Write REPORT.md for the revised 2026-12-07 sample.

Reads results.json and review.json (same shapes as the 2026-10-20 revision),
plus the sampling artifacts under sample/ produced by sample.py, fetch.py and
docs_check.py. Every count is computed from those files; the only hardcoded
strings are method prose. The 2026-10-20 revision stays available under
archive/2026-10-20/ and its headline.json feeds the revision note's
before/after table. Also writes headline.json.

Usage: python3 -I report.py
"""
import json, pathlib

HERE = pathlib.Path(__file__).resolve().parent
SAMPLE = HERE / "sample"
results = json.load(open(HERE / "results.json"))
review = json.load(open(HERE / "review.json"))
accounting = json.load(open(SAMPLE / "accounting.json"))
searches = json.load(open(SAMPLE / "searches.json"))
pins = json.load(open(SAMPLE / "pins.json"))
docs = json.load(open(HERE / "docs-check.json"))
old_headline = json.load(open(HERE / "archive/2026-10-20/headline.json"))
totals = sorted({r["total"] for q in searches["queries"] for r in q["requests"] if r.get("total")})
total_min, total_max = f"{totals[0]:,}", f"{totals[-1]:,}"

n = len(results)
dl = sum(r["downloads_last_month"] for r in results)
by = {r["package"]: r for r in results}

tele = review["telemetry"]
undoc = review["third_party_endpoints_not_in_readme"]
exec_ = sorted(r["package"] for r in results if r["summary"]["exec"])
home = sorted(r["package"] for r in results if r["summary"]["home_dir"])
secrets = sorted(r["package"] for r in results if r["summary"]["secret_env"])
no_readme = sorted(r["package"] for r in results if not r.get("readme", True))

undisclosed = [k for k, v in tele.items() if v["readme_disclosure"] == "none"]
partial = [k for k, v in tele.items() if v["readme_disclosure"].startswith("config key")]


def pct(x):
    return f"{100 * x / n:.0f}%"


lines = []
w = lines.append
w("# Static source observations from 50 sampled MCP server packages")
w("")
w(f"Revision of 2026-12-07. This report supersedes the [2026-10-20 revision](archive/2026-10-20/REPORT.md), "
  "which stays available unchanged as a historical record. The revision repairs the sample behind this study: "
  "every download count is a verified registry observation, every excluded candidate has a recorded reason, "
  "the ranking and exclusion rules are stated below, and every candidate is accounted for at each step. "
  "The full audit trail is in [sample/](sample/accounting.json).")
w("")
w(f"Exploratory static source-code review of {n} MCP server packages selected from an npm candidate set, "
  f"read at cited file and line locations. Scan date {review['reviewed_on']}. Published tarballs "
  "were downloaded and extracted in isolation; no package code, `npm install`, or lifecycle scripts were run. "
  "The observations are code markers, not runtime emissions, behavior, intent, or vulnerability findings.")
w("")
w("## How the sample was drawn")
w("")
w(f"The 50 packages are the candidates with the highest verified last-month downloads inside the window "
  f"{accounting['download_window']}, after deterministic exclusions, ranked by verified downloads "
  "(descending, ties broken by package name). The chain, accounted for machine-readably in "
  "[sample/accounting.json](sample/accounting.json):")
w("")
w(f"- Four npm registry searches (`mcp server`, `mcp-server`, `keywords:mcp`, `model context protocol server`), "
  f"one maximum page (250 results) per query: {accounting['raw_total_hits']} raw results, "
  f"{accounting['union']} unique packages after deduplication. The registry's own match estimates for these "
  f"queries run from {total_min} to {total_max} (recorded per request in [sample/searches.json](sample/searches.json)), "
  f"so any retrieval is a bounded relevance-ranked slice; one maximum page "
  f"per query is the narrowest retrieval consistent with the documented method and with the original revision's "
  f"703-package scale. The original materials did not record pagination depth.")
w(f"- Every unique candidate was looked up against `api.npmjs.org/downloads/point` for the window "
  f"{accounting['download_window']}. {accounting['lookup_failures']} lookups failed; a failed lookup is recorded "
  f"as an error and is never ranked and never recorded as zero. {accounting['union'] - accounting['lookup_failures']} "
  f"candidates carry verified counts.")
w(f"- {accounting['excluded']} candidates were excluded under the rule below, each with one recorded reason in "
  f"[sample/exclusions.json](sample/exclusions.json). {accounting['selected']} were selected; "
  f"{accounting['not_selected_below_top_50']} verified candidates ranked below the cut.")
w(f"- Identity check: {accounting['lookup_failures']} + {accounting['excluded']} + {accounting['selected']} + "
  f"{accounting['not_selected_below_top_50']} = {accounting['union']}.")
w("")
w("Exclusion rule (the narrowest rule the original report documents): candidates that are clients, SDKs, "
  "adapters, frameworks, transports, or platform binaries are excluded. A candidate that also describes itself "
  "as an MCP server is kept; the original hand exclusion of self-described MCP servers such as "
  "`@akutishevsky/lunchmoney-mcp` is reported as an ambiguity of the old undocumented rule, not repeated.")
w("")
w("Reconciliation with the 2026-10-20 revision: the old materials said the searches returned 703 unique "
  "packages while `ranked.json` held 571 rows, a 132-candidate gap that was never accounted for. This revision's "
  f"chain makes every transition explicit. Today's registry differs from October's, so counts legitimately differ "
  f"({accounting['union']} unique now); the original ranked.json recorded 434 zeros, many of them failed lookups, "
  "and this revision has none.")
w("")
w(f'The per-package table below shows the scanner\'s raw flags, before the case-by-case review. Its "Undocumented" column '
  f"lists hosts outside the documentation baseline below; after the case-by-case review, {len(undoc)} packages name such "
  "a host, as the headline findings say.")
w("")
w("## Documentation baseline")
w("")
w(review["documentation_baseline"])
w("")
w("A wider baseline counts every README file in the package in any language, every other document shipped for "
  "the user, and every package.json field. It leaves out instruction files bundled for the AI app. Under it, "
  f"{docs['counts']['wider_rule']} of the {docs['counts']['study_rule']} packages remain. If bundled instruction "
  f"files also count, {docs['counts']['wider_rule_with_bundled_instructions']} remain. "
  f"The {docs['analytics_or_telemetry_packages']} packages with analytics or telemetry markers stay "
  f"{docs['analytics_or_telemetry_packages']}, because that count comes from code. "
  "[docs-check.json](docs-check.json) gives each flagged host's disposition, the tarball integrity hash and where "
  "each host appears across the wider documentation sets.")
w("")
w("## Headline findings")
w("")
w(f"- **{len(undoc)} of {n} ({pct(len(undoc))}) include a third-party endpoint in source that neither the main README nor the five `package.json` fields name.** Under the wider documentation baseline, the count is {docs['counts']['wider_rule']}.")
tele_n = len(tele) - len(undisclosed) - len(partial)
w(f"- **{len(tele)} of {n} ({pct(len(tele))}) include source markers associated with analytics or telemetry.** Main-README disclosure: "
  f"none for {len(undisclosed)} ({', '.join('`'+k+'`' for k in undisclosed)}); "
  f"config key only for {len(partial)} ({', '.join('`'+k+'`' for k in partial)}); "
  f"the remaining {tele_n} mention it.")
w(f"- **{len(exec_)} of {n} ({pct(len(exec_))}) contain process-spawning markers** (`child_process` import or `execSync`/`spawnSync`/`execFileSync`).")
w(f"- **{len(home)} of {n} ({pct(len(home))}) contain home-directory resolution markers.**")
w(f"- **{len(secrets)} of {n} ({pct(len(secrets))}) read environment-variable names commonly used for API keys, tokens, or secrets.**")
nr = len(no_readme)
w(f"- {nr} package{'s' if nr != 1 else ''} ship{'s' if nr == 1 else ''} without a README in the tarball ({', '.join('`'+k+'`' for k in no_readme)}).")
for k, v in review.get("notable", {}).items():
    if k not in undoc and k not in tele:
        w(f"- {v} (`{k}`).")
w("")
w("None of these observations is an accusation. Many reflect ordinary engineering choices. The cited files and lines let readers inspect the source marker; "
  "a static marker does not establish behavior in an individual installation or run.")
w("")
w("## Revision note: what changed from 2026-10-20")
w("")
w("| Measure | 2026-10-20 | 2026-12-07 |")
w("|---|---:|---:|")
w(f"| Sample | {old_headline['packages']} packages, partly unverified counts | {n} packages, all counts verified |")
w(f"| Third-party endpoints not in main README | {old_headline['third_party_not_in_readme']} | {len(undoc)} |")
w(f"| Telemetry / analytics markers | {old_headline['telemetry']} | {len(tele)} |")
w(f"| Telemetry undisclosed in README | {old_headline['telemetry_undisclosed']} | {len(undisclosed)} |")
w(f"| Process-spawning markers | {old_headline['exec']} | {len(exec_)} |")
w(f"| Home-directory markers | {old_headline['home_dir']} | {len(home)} |")
w(f"| Secret env-var names | {old_headline['secret_env']} | {len(secrets)} |")
w(f"| Packages without README | {old_headline['no_readme']} | {len(no_readme)} |")
w("")
w("The counts differ because the sample was redrawn with verified counts and a recorded reason for every "
  "exclusion, and because the registry changed between the two dates. Each row's evidence is in results.json, "
  "evidence.jsonl, review.json and docs-check.json at both revisions.")
w("")
w("## Telemetry and analytics")
w("")
w("| Package | Downloads/mo | Source observation | README |")
w("|---|---:|---|---|")
for k, v in sorted(tele.items(), key=lambda kv: -by[kv[0]]["downloads_last_month"]):
    w(f"| `{k}` | {by[k]['downloads_last_month']:,} | `{v['host']}` — {v['what']} | {v['readme_disclosure']} |")
w("")
w("## Third-party endpoints not named in the main README")
w("")
w("| Package | Downloads/mo | Source observation |")
w("|---|---:|---|")
for k, v in sorted(undoc.items(), key=lambda kv: -by[kv[0]]["downloads_last_month"]):
    for item in v:
        w(f"| `{k}` | {by[k]['downloads_last_month']:,} | {item} |")
w("")
w("## Additional static observations")
w("")
for k, v in review["notable"].items():
    w(f"- `{k}`: {v}")
w("")
w("## Static source markers in the 50-package sample")
w("")
w("The `exec`, `home dir`, `secrets in env`, and `eval` columns are markers found in static source. A blank cell means the scan did not record that marker; it is not a runtime result.")
w("")
w((HERE / "table.md").read_text())
w("")
w("## Method")
w("")
w("1. Candidates came from four npm registry searches (`mcp server`, `mcp-server`, `keywords:mcp`, `model context protocol server`), one maximum page (250 results, the API's largest page) per query; "
  f"{accounting['raw_total_hits']} raw results, {accounting['union']} unique packages after deduplication. Raw identities, request timestamps and HTTP statuses are in [sample/searches.json](sample/searches.json) and [sample/dedup.json](sample/dedup.json).")
w(f"2. Every unique candidate was ranked by verified downloads in the window {accounting['download_window']} from `api.npmjs.org`; {accounting['lookup_failures']} lookups failed and those candidates were not ranked. "
  "Clients, SDKs, frameworks, adapters, transports, and platform binaries were excluded under the rule in 'How the sample was drawn', with one recorded reason per excluded candidate. "
  "The 50 candidates with the highest verified counts are listed in [packages.txt](packages.txt). [sample/downloads.json](sample/downloads.json) records every lookup.")
w("3. Each sampled package's published tarball was downloaded from the registry, checked against the registry's integrity hash, and extracted into an isolated directory. No `npm install`, lifecycle scripts, or package code were run. "
  "Name, version, tarball URL, integrity hash and verification status per package are in [sample/pins.json](sample/pins.json).")
w("4. [scan.py](scan.py) reads every `.js`, `.mjs`, `.cjs`, `.jsx`, `.ts`, `.tsx`, `.mts` and `.cts` file outside test, example, documentation, `.github` and `node_modules` directories, skips `.d.ts` and `.map` files, and checks only the first 20,000 characters of each line. It records scheme URLs in non-comment code (excluding lines that carry documentation text or example domains), analytics hosts, `child_process` use and `execSync`, `spawnSync` or `execFileSync` calls, home-directory resolution, and names read from the environment. The documentation baseline above decides which hosts count as documented.")
w("5. Every flagged package was then read case-by-case at the cited location. [review.json](review.json) records the review, including dropped false positives and reasons. The review was done by the Lugano AI research worker who reran the pipeline; it is not an independent review.")
w("")
w("## Limits")
w("")
w("- Static only. A host or capability marker in code is not proof of a runtime request, behavior, or vulnerability; requests can also be assembled from strings the scanner cannot join.")
w("- The main README is a proxy for documentation. Vendors may document endpoints elsewhere, including READMEs in other languages in the same package (see Documentation baseline).")
w("- Bundled dependencies inside the tarball are scanned; transitive dependencies installed at runtime are not.")
w("- Capability flags describe source patterns and possible code paths, not what happens in a given session.")
w(f"- The sample is {n} packages selected from a {accounting['union']}-package candidate set drawn on {accounting['run_date']}. Rankings reflect one month of npm downloads and change quickly.")
w(f"- The four searches return registry-estimated totals of {total_min}-{total_max} matches, recorded per request in [sample/searches.json](sample/searches.json); the candidate set is the bounded relevance-ranked slice documented in step 1, not the full match set.")
w("")
w("## Reproduce")
w("")
w("From a fresh checkout, redraw the sample and validate the whole chain (public registry/API requests only):")
w("")
w("```bash")
w("python3 -I sample.py            # four searches, dedup, verified download lookups, exclusion proposals")
w("# review sample/classification.json, record the review decisions in sample/exclusion-decisions.json")
w("python3 -I sample.py --finalize # exclusions, ranking, packages.txt, sample/accounting.json")
w("python3 -I fetch.py             # pin, download, hash-verify, extract the 50 tarballs")
w("python3 -I scan.py pkgs packages.txt ranked.json .")
w("# case-by-case review of flagged packages writes review.json; then:")
w("python3 -I docs_check.py        # wider-documentation check of the kept hosts")
w("python3 -I report.py            # regenerate REPORT.md and headline.json")
w("python3 -I validate.py          # accounting, pins, byte-identical regeneration")
w("```")
w("")
w("Data and review files: [packages.txt](packages.txt) (sample), [ranked.json](ranked.json) (verified download counts), [results.json](results.json) (source markers per package), [evidence.jsonl](evidence.jsonl) (cited file and line records), [review.json](review.json) (case-by-case review by the AI research worker, not independent), [docs-check.json](docs-check.json) (documentation check of the flagged hosts), [summary.json](summary.json) (scanner counts before the case-by-case review), [table.md](table.md), and [sample/](sample/) (search, dedup, download, exclusion, accounting and pin records). The original revision is under [archive/2026-10-20/](archive/2026-10-20/REPORT.md).")
(HERE / "REPORT.md").write_text("\n".join(lines) + "\n")
json.dump({"packages": n, "downloads_last_month": dl, "third_party_not_in_readme": len(undoc), "telemetry": len(tele),
           "telemetry_undisclosed": len(undisclosed), "telemetry_config_key_only": len(partial), "exec": len(exec_),
           "home_dir": len(home), "secret_env": len(secrets), "no_readme": len(no_readme)},
          open(HERE / "headline.json", "w"), indent=1)
print(open(HERE / "headline.json").read())
