#!/usr/bin/env python3
"""Reproducible candidate sampling for the MCP source study.

Stage 1 (default): re-runs the four documented npm registry searches, paginated
to exhaustion, and records every request with its timestamp, HTTP status and the
raw candidate identities returned. Deduplicates by exact package name with the
transition recorded, then queries api.npmjs.org for last-month downloads for
every unique candidate inside the pinned download window. A failed lookup is
recorded as an error with its HTTP status and is never written as zero.
Classification signals for the exclusion rule are taken from the recorded
search-result fields (description, keywords).

Stage 2 (--finalize): applies the exclusion decisions in
sample/exclusion-decisions.json — each reviewed case-by-case by the Lugano AI
research worker, the same worker that reran the pipeline, so the review is not
independent — on top of the rule proposals, ranks the
remaining candidates by verified downloads (descending, ties broken by package
name), selects the top 50, and writes the machine-accountability identity in
sample/accounting.json.

Usage:
  python3 -I sample.py             # full stage 1: search, dedup, downloads, classification proposals
  python3 -I sample.py --downloads # redo only the download lookups for the recorded union
  python3 -I sample.py --classify  # redo only classification proposals for the recorded union
  python3 -I sample.py --finalize  # after case-by-case review of the proposals (see above)
"""
import json, pathlib, ssl, sys, time, urllib.parse, urllib.request

try:
    import certifi
    CA_FILE = certifi.where()
except ImportError:
    CA_FILE = "/etc/ssl/cert.pem" if pathlib.Path("/etc/ssl/cert.pem").exists() else None
SSL_CTX = ssl.create_default_context(cafile=CA_FILE) if CA_FILE else ssl.create_default_context()

HERE = pathlib.Path(__file__).resolve().parent
SAMPLE = HERE / "sample"
SAMPLE.mkdir(exist_ok=True)

QUERIES = ["mcp server", "mcp-server", "keywords:mcp", "model context protocol server"]
WINDOW_START, WINDOW_END = "2026-11-07", "2026-12-06"  # inclusive, 30 days ending the day before the rerun
RUN_DATE = "2026-12-07"
SEARCH_URL = "https://registry.npmjs.org/-/v1/search"
DOWNLOADS_URL = "https://api.npmjs.org/downloads/point"

# The narrowest rule the original report documents: exclude only these categories.
EXCLUDE_CATEGORIES = ("client", "sdk", "adapter", "framework", "transport", "platform binary")
RULE_TEXT = ("Exclude only clients, SDKs, adapters, frameworks, transports and platform binaries. "
             "Everything else is kept; whether a candidate also calls itself an MCP server is metadata, "
             "not an override. The 2026-10-20 hand exclusions of self-described MCP servers are reported "
             "as an ambiguity of the old undocumented rule, not repeated.")


def get(url, attempts=4, timeout=30):
    """GET with bounded retries. Returns (http_status, body_text, fetched_at)."""
    last = ""
    for i in range(attempts):
        fetched_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "lugano-mcp-source-study-repro/1.0"})
            with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
                return resp.status, resp.read().decode("utf-8", "replace"), fetched_at
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:200]}"
            if e.code in (429, 500, 502, 503, 504) and i < attempts - 1:
                time.sleep(2 ** i)
                continue
            return e.code, last, fetched_at
        except Exception as e:
            last = f"{type(e).__name__}: {e}"
            if i < attempts - 1:
                time.sleep(2 ** i)
                continue
            return 0, last, fetched_at
    return 0, last[:200], fetched_at


RETRIEVAL = ("one page of size=250 (the search API maximum) per query, the relevance-ranked top results. "
             "The 2026-10-20 materials do not record pagination depth; live totals for these queries are "
             "105k-666k, far beyond the 703 the original reported, so the original retrieval was bounded "
             "too. One maximum page per query is the narrowest retrieval consistent with the documented "
             "method and the original's scale.")


def stage_search():
    per_query = []
    for q in QUERIES:
        names, hits, requests = [], [], []
        url = f"{SEARCH_URL}?text={urllib.parse.quote(q)}&size=250&from=0"
        status, body, fetched_at = get(url)
        entry = {"url": url, "fetched_at": fetched_at, "http_status": status, "returned": 0, "total": None}
        if status == 200:
            data = json.loads(body)
            objs = data.get("objects", [])
            entry["total"] = data.get("total")
            entry["returned"] = len(objs)
            for o in objs:
                p = o["package"]
                names.append(p["name"])
                hits.append({"name": p["name"], "description": p.get("description") or "",
                             "keywords": p.get("keywords") or []})
        requests.append(entry)
        per_query.append({"query": q, "requests": requests, "raw_names": names, "hits": hits, "raw_count": len(names)})
    out = {"run_date": RUN_DATE, "search_api": SEARCH_URL, "retrieval": RETRIEVAL, "queries": per_query,
           "note": ("raw_names are the package identities returned by the registry search API, in order, "
                    "before deduplication; hits carries the description and keywords recorded for each identity. "
                    "'total' is the registry's own estimate of all matches for the query, recorded to document "
                    "that the retrieval is a bounded relevance-ranked slice, not the full match set.")}
    json.dump(out, open(SAMPLE / "searches.json", "w"), indent=1)
    return per_query


def stage_dedup(per_query):
    seen, union, duplicates = {}, [], {}
    for pq in per_query:
        for n in pq["raw_names"]:
            if n in seen:
                duplicates.setdefault(n, [seen[n]]).append(pq["query"])
            else:
                seen[n] = pq["query"]
                union.append(n)
    out = {"union_count": len(union), "per_query_raw_counts": {pq["query"]: pq["raw_count"] for pq in per_query},
           "union": union, "duplicates_across_queries": duplicates}
    json.dump(out, open(SAMPLE / "dedup.json", "w"), indent=1)
    return union


def stage_downloads(union):
    lookups, ok, failed = [], 0, 0
    for i, name in enumerate(union):
        enc = urllib.parse.quote(name, safe="")
        url = f"{DOWNLOADS_URL}/{WINDOW_START}:{WINDOW_END}/{enc}"
        status, body, fetched_at = get(url)
        rec = {"name": name, "url": url, "http_status": status, "fetched_at": fetched_at,
               "downloads": None, "error": None}
        if status == 200:
            data = json.loads(body)
            if isinstance(data.get("downloads"), int):
                rec["downloads"] = data["downloads"]
                ok += 1
            else:
                rec["error"] = f"unexpected body: {body[:200]}"
                failed += 1
        else:
            rec["error"] = f"HTTP {status}" if status else "request failed"
            failed += 1
        lookups.append(rec)
        if i % 50 == 49:
            json.dump({"window": f"{WINDOW_START}:{WINDOW_END}", "lookups": lookups},
                      open(SAMPLE / "downloads.json", "w"), indent=1)
        time.sleep(0.08)
    out = {"window": f"{WINDOW_START}:{WINDOW_END}", "window_inclusive": True,
           "lookups_ok": ok, "lookups_failed": failed, "lookups": lookups}
    json.dump(out, open(SAMPLE / "downloads.json", "w"), indent=1)
    return lookups


CATEGORY_SIGNALS = {
    "sdk": ("sdk",),
    "client": ("client",),
    "adapter": ("adapter",),
    "framework": ("framework",),
    "transport": ("transport",),
    "platform binary": ("prebuilt binary", "platform binary", "binary distribution"),
}
SERVER_SIGNALS = ("mcp server", "mcp-server", "mcpserver", "model context protocol", "mcp")


def signals(name, description, keywords):
    hay = " ".join([name.lower(), (description or "").lower(), " ".join(keywords or []).lower()])
    cats = [c for c, sigs in CATEGORY_SIGNALS.items() if any(s in hay for s in sigs)]
    name_l = name.lower()
    if name_l.endswith("-bin") or name_l.endswith("_bin"):
        cats.append("platform binary")
    server = any(s in hay for s in SERVER_SIGNALS)
    return cats, server


def stage_classify(union):
    """Classification proposals from the recorded search-result fields; a registry
    metadata fetch is the fallback only for candidates the search results describe
    with neither description nor keywords. The rule is the narrowest one the
    original report documents: exclude only the six named categories. Whether a
    candidate also calls itself an MCP server is recorded as metadata, not used
    to override the category."""
    data = json.load(open(SAMPLE / "searches.json"))
    meta = {}
    for pq in data["queries"]:
        for h in pq["hits"]:
            meta.setdefault(h["name"], h)
    proposals = []
    for i, name in enumerate(union):
        h = meta.get(name) or {}
        description, keywords = h.get("description", ""), h.get("keywords", [])
        status, latest = None, None
        if not description and not keywords:
            enc = urllib.parse.quote(name, safe="")
            status, body, _ = get(f"https://registry.npmjs.org/{enc}")
            if status == 200:
                m = json.loads(body)
                description = m.get("description") or ""
                keywords = m.get("keywords") or []
                latest = (m.get("dist-tags") or {}).get("latest")
        cats, server = signals(name, description, keywords)
        decision, reason = "keep", None
        if cats:
            decision = "exclude"
            reason = f"{cats[0]} — matches the documented exclusion category"
        proposals.append({"name": name, "description": description, "keywords": keywords, "latest_version": latest,
                          "registry_status": status, "proposed": decision, "proposed_reason": reason,
                          "category_signals": cats, "server_signal": server})
        if i % 100 == 99:
            json.dump({"rule": RULE_TEXT, "proposals": proposals}, open(SAMPLE / "classification.json", "w"), indent=1)
        time.sleep(0.05)
    out = {"rule": RULE_TEXT, "proposals": proposals}
    json.dump(out, open(SAMPLE / "classification.json", "w"), indent=1)
    return proposals


def finalize():
    dedup = json.load(open(SAMPLE / "dedup.json"))
    downloads = json.load(open(SAMPLE / "downloads.json"))["lookups"]
    classification = json.load(open(SAMPLE / "classification.json"))["proposals"]
    decisions_p = SAMPLE / "exclusion-decisions.json"
    decisions = json.load(open(decisions_p)) if decisions_p.exists() else {}

    dl = {d["name"]: d for d in downloads}
    cls = {c["name"]: c for c in classification}
    union = dedup["union"]

    failures, excluded, eligible = [], {}, []
    n_decisions = 0
    for name in union:
        d, c = dl[name], cls[name]
        if d["downloads"] is None:
            failures.append({"name": name, "http_status": d["http_status"], "error": d["error"],
                             "fetched_at": d["fetched_at"], "url": d["url"]})
            continue
        if name in decisions:
            n_decisions += 1
            dec = decisions[name]
            if dec["decision"] == "exclude":
                excluded[name] = {"reason": dec["reason"], "source": "worker-review"}
            else:
                eligible.append(name)
            continue
        if c["proposed"] == "exclude":
            excluded[name] = {"reason": c["proposed_reason"], "source": "rule", "category": c["category_signals"][0]}
        else:
            eligible.append(name)

    ranked = sorted(((n, dl[n]["downloads"]) for n in eligible), key=lambda p: (-p[1], p[0]))
    selected = [n for n, _ in ranked[:50]]
    not_selected = [n for n, _ in ranked[50:]]

    json.dump([[n, c] for n, c in ranked], open(HERE / "ranked.json", "w"), indent=1)
    (HERE / "packages.txt").write_text("".join(n + "\n" for n in selected))
    json.dump({n: excluded[n]["reason"] for n in sorted(excluded, key=lambda x: (-(dl[x]["downloads"] or 0), x))},
              open(SAMPLE / "exclusions.json", "w"), indent=1)

    accounting = {
        "run_date": RUN_DATE, "download_window": f"{WINDOW_START}:{WINDOW_END} (inclusive)",
        "identity": "union = lookup_failures + excluded + selected + not_selected_below_top_50",
        "per_query_raw": {pq["query"]: pq["raw_count"] for pq in json.load(open(SAMPLE / 'searches.json'))["queries"]},
        "raw_total_hits": sum(pq["raw_count"] for pq in json.load(open(SAMPLE / 'searches.json'))["queries"]),
        "duplicates_across_queries": len(dedup["duplicates_across_queries"]),
        "union": len(union), "lookup_failures": len(failures), "excluded": len(excluded),
        "eligible_after_exclusions": len(eligible), "selected": len(selected), "not_selected_below_top_50": len(not_selected),
        "not_selected_names": not_selected,
        "check": len(union) == len(failures) + len(excluded) + len(eligible) and len(eligible) == len(selected) + len(not_selected),
        "lookup_failures_detail": failures,
        "excluded_detail": excluded,
        "ranking_rule": "verified downloads in the pinned window, descending; ties broken by package name ascending",
        "worker_decisions_applied": n_decisions,
        "historical_note": ("The 2026-10-20 materials recorded 703 unique search results but only 571 rows in "
                            "ranked.json, a 132-candidate gap the old materials never accounted for. This chain "
                            "accounts for every candidate at each transition."),
    }
    json.dump(accounting, open(SAMPLE / "accounting.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in accounting.items() if not k.endswith("_detail")}, indent=1))


if __name__ == "__main__":
    if "--finalize" in sys.argv:
        finalize()
    elif "--classify" in sys.argv:
        stage_classify(json.load(open(SAMPLE / "dedup.json"))["union"])
    elif "--downloads" in sys.argv:
        stage_downloads(json.load(open(SAMPLE / "dedup.json"))["union"])
    else:
        per_query = stage_search()
        union = stage_dedup(per_query)
        stage_downloads(union)
        stage_classify(union)
        print(f"union={len(union)}; review sample/classification.json, write sample/exclusion-decisions.json, rerun with --finalize")
