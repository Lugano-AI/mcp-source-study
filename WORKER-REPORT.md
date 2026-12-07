# MCP source-study reproducibility worker — deliverables (item 3)

## Branch / PR
- Branch: `revised-sample-2026-12-07` on `Lugano-AI/mcp-source-study`
- PR: https://github.com/Lugano-AI/mcp-source-study/pull/1 (OPEN, mergeable, no CI configured; not merged, per instructions)
- Commit: `5a383bf` "Redraw the sample with a verified, fully accounted sampling chain"

## Scratch path
- Working repo: `/var/folders/fx/c98y0zyn5sb_yqlm47zbqsgh0000gr/T/mcp-source-study.XXXXXX.uJ2A03H0tp/mcp-source-study`
- Clean-room rerun dir: `/var/folders/fx/c98y0zyn5sb_yqlm47zbqsgh0000gr/T/mcp-source-study.XXXXXX.uJ2A03H0tp/clean-rerun`
- lugano-concepts and lugano.ai untouched.

## Exact sampling window
- Download window: **2026-11-07 to 2026-12-06 inclusive** (30 days ending the day before the rerun), pinned in every artifact.
- Rerun/scan date: 2026-12-07.

## Before / after counts
| Measure | 2026-10-20 (archived) | 2026-12-07 (revised) |
|---|---:|---:|
| Candidate accounting | 703 search hits, 571 ranked, 132 unexplained | 1000 raw / 707 union = 1 lookup failure + 109 excluded + 50 selected + 547 below cut |
| Zero-download rows | 434 (many failed lookups) | 0 (1 lookup failure recorded as error, unranked) |
| Exclusions with a recorded reason | 69 had none | all 109 have one |
| Third-party endpoints not in main README | 8/50 | 15/50 |
| Telemetry / analytics markers | 5/50 (2 README-undisclosed) | 6/50 (1 README-undisclosed, 1 config-key-only) |
| Process-spawning markers | 20/50 | 25/50 |
| Home-directory markers | 16/50 | 30/50 |
| Secret env-var names | 24/50 | 21/50 |
| Packages without README | 2 | 1 |
| Total sample downloads/mo | 19,646,724 | 124,205,733 |

## What changed in the repo
- `archive/2026-10-20/` — original study frozen verbatim (REPORT.md, ranked.json, packages.txt, results.json, evidence.jsonl, review.json, docs-check.json, headline.json, summary.json, table.md).
- New scripts (same stdlib idiom): `sample.py` (search/dedup/download/classify/finalize), `fetch.py` (pin/hash-verify/extract), `validate.py` (checks), `docs_check.py` (wider-documentation check).
- Extended: `report.py` (revision-aware), `README.md`, `.gitignore` (ignores pkgs/, tarballs/).
- New data: `sample/{searches,dedup,downloads,classification,exclusion-decisions,exclusions,accounting,pins}.json`; refreshed top-level `REPORT.md`, `packages.txt`, `ranked.json`, `results.json`, `evidence.jsonl`, `review.json`, `docs-check.json`, `headline.json`, `summary.json`, `table.md`.

## Reproduction commands and outputs
From a fresh checkout (public registry/API only; no package code executed):
```
python3 -I sample.py            # 4 searches x 250, dedup -> 707, 706 verified lookups, 1 failure
python3 -I sample.py --finalize # ranked.json, packages.txt, sample/accounting.json
python3 -I fetch.py             # 50/50 pins sha512-verified, extracted to pkgs/
python3 -I scan.py pkgs packages.txt ranked.json .
# case-by-case review -> review.json
python3 -I docs_check.py && python3 -I report.py && python3 -I validate.py
```
- `validate.py` output: 18/18 PASS (accounting identity, per-candidate accounting, no failure ranked, no zero-coercion, 50/50 verified pins, byte-identical scan and report regeneration).
- Clean-room rerun (second dir, same commands): identical 50-package sample and order, identical top-50 counts (50/50), identical headline numbers, all pins verified. Only variance: transient npm 429s raised recorded lookup failures 1 -> 4 (never zeroed; no effect on the sample).

## Documented judgment calls (in REPORT.md and artifacts)
1. Search totals are 105,806-666,603 per query; the original 703 implies bounded retrieval. Used one maximum page (250) per query — narrowest retrieval consistent with the documented method; recorded in `sample/searches.json`.
2. Exclusion rule = the six documented categories only. 109 proposals + case-by-case review by the Lugano AI research worker (150 decisions recorded). The reviewing worker is the same worker that reran the pipeline, so the review is not independent. Self-described MCP servers matching no category stay in; the original's unexplained hand exclusions of such packages are reported as an ambiguity, not repeated.
3. The one failure (`@transcend-io/mcp-server-policy`, HTTP 429) is excluded from ranking by rule; on rerun it verified fine with >30k downloads but stays unranked in the committed artifacts.

## Test / check results
- No test suite exists in the repo (none added — per instructions, checks only).
- `python3 -I validate.py`: ALL CHECKS PASSED (18/18), in both the main tree and the clean-room rerun.

## Remaining limits
- Sample is a bounded relevance-ranked slice, not the full registry match set (documented in REPORT.md Limits).
- The revised case-by-case reviews (exclusion decisions and flag review) were performed by the Lugano AI research worker that reran the pipeline; they are labeled as such in review.json and sample/accounting.json and are not independent reviews.
- Download counts are historical for the pinned window and stable; search rankings can drift with the registry.
- `pkgs/` and `tarballs/` are gitignored (707 MB / 189 MB locally); pins.json allows exact re-download.
- PR #1 has no CI; merge decision belongs to the owner. Review requests will be handled by this worker if they arrive.

## Patch brief for the website article (factual, no prose rewrite)
- The study page may state: sample redrawn 2026-12-07 with a fully verified and accounted pipeline; download window 2026-11-07..2026-12-06; every candidate accounted for (707 = 1 failed lookup + 109 excluded with recorded reasons + 50 selected + 547 below the cut); the 703-vs-571 gap is closed by the published accounting chain; zero-download rows eliminated.
- Revised headline numbers for the essay's claims: third-party endpoints not named in main README 15/50 (was 8/50); telemetry markers 6/50 (was 5/50), of which 1 README-undisclosed (was 2); exec markers 25/50 (was 20/50); home-dir markers 30/50 (was 16/50); secret env-var names 21/50 (was 24/50); no-README packages 1 (was 2).
- Notable package-level changes vs the old sample: `chrome-devtools-mcp` (11.15M verified downloads; was recorded as 0), `@sentry/mcp-server` and `@supabase/mcp-server-supabase` remain; new entrants include `@storybook/addon-mcp`, `fallow`, `agent-device`, `desktop-commander` (telemetry.proxy + hardcoded Supabase backends), `next-devtools-mcp` (telemetry.nextjs.org), `claude-mem` (PostHog analytics with README disclosure), `@sap-ux/fiori-mcp-server` (App Insights snippet).
- Review provenance for the article's methods wording: the revised manual (case-by-case) review — both the 150 exclusion decisions and the flag-by-flag review behind review.json — was performed by the Lugano AI research worker that reran the pipeline. It is not an independent review, and the article should not describe it as human-reviewed or independently reviewed. The original 2026-10-20 revision's review record is unchanged in archive/2026-10-20/.
- Suggested citation target: https://github.com/Lugano-AI/mcp-source-study/tree/revised-sample-2026-12-07 (REPORT.md revision note has the before/after table).
