# MCP source study

We read the published source of 50 MCP server packages, the add-ons that give AI apps tools, and checked the hosts each package's code names against its main README and five package.json fields. We never installed or ran any of them.

The essay is at [lugano.ai/research/mcp-access-study](https://lugano.ai/research/mcp-access-study/). [REPORT.md](REPORT.md) is the full report for the revised 2026-12-07 sample. It explains how the sample was drawn, and why the counts hold for these 50 packages only.

## Revisions

- **2026-12-07 (current):** the repaired sample. Every download count is a verified registry observation for the pinned window 2026-11-07 to 2026-12-06; every excluded candidate has one recorded reason; the ranking and exclusion rules are stated in the report; and every candidate is accounted for at each step (`sample/accounting.json`). No failed lookup is recorded as zero.
- **2026-10-20 (historical):** the original sample, preserved unchanged under [archive/2026-10-20/](archive/2026-10-20/REPORT.md). Its `ranked.json` recorded 0 for 434 of 571 candidates, many of them failed lookups, and 69 exclusions had no recorded reason. It remains available as the record behind the original essay.

## What's here

- `sample.py`, `fetch.py`, `validate.py`: the sampling chain (searches, deduplication, verified download lookups, exclusions, ranking, selection; then pin, hash-verify and extract; then validation).
- `scan.py`: the static scanner.
- `report.py`, `docs_check.py`: rebuild the report, the headline counts, and the wider-documentation check from the scan results and the review.
- `sample/`: the sampling audit trail (searches, dedup, downloads, classification, exclusion decisions, accounting, pins).
- `packages.txt`: the 50 packages. `ranked.json`: the verified download ranking behind the sample.
- `results.json`, `summary.json`, `headline.json`, `table.md`: per-package results and the counts.
- `review.json`: the case-by-case review of every host-flagged package, by the Lugano AI research worker that reran the pipeline (not an independent review).
- `evidence.jsonl`: the file and line behind every observation.
- `docs-check.json`: the wider-documentation check of the kept hosts, with each tarball's integrity hash.

## Rerun it

Download and extract the packages yourself, each in its own directory, without installing them. Then:

```
python3 -I scan.py <extracted_pkgs_dir> packages.txt ranked.json .
python3 -I report.py
```

To redraw and validate the whole chain from scratch, see **Reproduce** in [REPORT.md](REPORT.md). `python3 -I validate.py` re-checks the accounting identity, the pins, and that the scan and report regenerate byte-identically.

A rerun on fresh downloads may not match exactly, since package versions keep changing.

## What it can't tell you

A code marker isn't a runtime request, a behavior, intent or a vulnerability. This is an exploratory study of a defined sample, so the counts hold for these 50 packages only.

## License

Apache License 2.0. See [LICENSE](LICENSE). Copyright 2026 Lugano AI Holdings LLC.
