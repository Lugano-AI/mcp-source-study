# Static source observations from 50 sampled MCP server packages

Revision of 2026-12-07. This report supersedes the [2026-10-20 revision](archive/2026-10-20/REPORT.md), which stays available unchanged as a historical record. The revision repairs the sample behind this study: every download count is a verified registry observation, every excluded candidate has a recorded reason, the ranking and exclusion rules are stated below, and every candidate is accounted for at each step. The full audit trail is in [sample/](sample/accounting.json).

Exploratory static source-code review of 50 MCP server packages selected from an npm candidate set, read at cited file and line locations. Scan date 2026-12-07. Published tarballs were downloaded and extracted in isolation; no package code, `npm install`, or lifecycle scripts were run. The observations are code markers, not runtime emissions, behavior, intent, or vulnerability findings.

## How the sample was drawn

The 50 packages are the candidates with the highest verified last-month downloads inside the window 2026-11-07:2026-12-06 (inclusive), after deterministic exclusions, ranked by verified downloads (descending, ties broken by package name). The chain, accounted for machine-readably in [sample/accounting.json](sample/accounting.json):

- Four npm registry searches (`mcp server`, `mcp-server`, `keywords:mcp`, `model context protocol server`), one maximum page (250 results) per query: 1000 raw results, 707 unique packages after deduplication. The registry's own match estimates for these queries run from 105,807 to 666,605 (recorded per request in [sample/searches.json](sample/searches.json)), so any retrieval is a bounded relevance-ranked slice; one maximum page per query is the narrowest retrieval consistent with the documented method and with the original revision's 703-package scale. The original materials did not record pagination depth.
- Every unique candidate was looked up against `api.npmjs.org/downloads/point` for the window 2026-11-07:2026-12-06 (inclusive). 1 lookups failed; a failed lookup is recorded as an error and is never ranked and never recorded as zero. 706 candidates carry verified counts.
- 109 candidates were excluded under the rule below, each with one recorded reason in [sample/exclusions.json](sample/exclusions.json). 50 were selected; 547 verified candidates ranked below the cut.
- Identity check: 1 + 109 + 50 + 547 = 707.

Exclusion rule (the narrowest rule the original report documents): candidates that are clients, SDKs, adapters, frameworks, transports, or platform binaries are excluded. A candidate that also describes itself as an MCP server is kept; the original hand exclusion of self-described MCP servers such as `@akutishevsky/lunchmoney-mcp` is reported as an ambiguity of the old undocumented rule, not repeated.

Reconciliation with the 2026-10-20 revision: the old materials said the searches returned 703 unique packages while `ranked.json` held 571 rows, a 132-candidate gap that was never accounted for. This revision's chain makes every transition explicit. Today's registry differs from October's, so counts legitimately differ (707 unique now); the original ranked.json recorded 434 zeros, many of them failed lookups, and this revision has none.

The per-package table below shows the scanner's raw flags, before the case-by-case review. Its "Undocumented" column lists hosts outside the documentation baseline below; after the case-by-case review, 15 packages name such a host, as the headline findings say.

## Documentation baseline

A host counts as documented when its registrable domain appears in the README file at the package root or in package.json homepage, description, author, repository or bugs, or when the host contains the package scope. READMEs in other languages and other shipped documents are outside this baseline; docs-check.json checks the flagged hosts against them.

A wider baseline counts every README file in the package in any language, every other document shipped for the user, and every package.json field. It leaves out instruction files bundled for the AI app. Under it, 13 of the 15 packages remain. If bundled instruction files also count, 12 remain. The 6 packages with analytics or telemetry markers stay 6, because that count comes from code. [docs-check.json](docs-check.json) gives each flagged host's disposition, the tarball integrity hash and where each host appears across the wider documentation sets.

## Headline findings

- **15 of 50 (30%) include a third-party endpoint in source that neither the main README nor the five `package.json` fields name.** Under the wider documentation baseline, the count is 13.
- **6 of 50 (12%) include source markers associated with analytics or telemetry.** Main-README disclosure: none for 1 (`figma-developer-mcp`); config key only for 1 (`nx-mcp`); the remaining 4 mention it.
- **25 of 50 (50%) contain process-spawning markers** (`child_process` import or `execSync`/`spawnSync`/`execFileSync`).
- **30 of 50 (60%) contain home-directory resolution markers.**
- **21 of 50 (42%) read environment-variable names commonly used for API keys, tokens, or secrets.**
- 1 package ships without a README in the tarball (`@supabase/mcp-server-supabase`).

None of these observations is an accusation. Many reflect ordinary engineering choices. The cited files and lines let readers inspect the source marker; a static marker does not establish behavior in an individual installation or run.

## Revision note: what changed from 2026-10-20

| Measure | 2026-10-20 | 2026-12-07 |
|---|---:|---:|
| Sample | 50 packages, partly unverified counts | 50 packages, all counts verified |
| Third-party endpoints not in main README | 8 | 15 |
| Telemetry / analytics markers | 5 | 6 |
| Telemetry undisclosed in README | 2 | 1 |
| Process-spawning markers | 20 | 25 |
| Home-directory markers | 16 | 30 |
| Secret env-var names | 24 | 21 |
| Packages without README | 2 | 1 |

The counts differ because the sample was redrawn with verified counts and a recorded reason for every exclusion, and because the registry changed between the two dates. Each row's evidence is in results.json, evidence.jsonl, review.json and docs-check.json at both revisions.

## Telemetry and analytics

| Package | Downloads/mo | Source observation | README |
|---|---:|---|---|
| `@wonderwhy-er/desktop-commander` | 5,309,704 | `telemetry.desktopcommander.app` — Source defines TELEMETRY_PROXY_URL 'https://telemetry.desktopcommander.app/mp/collect' plus a hardcoded Google Cloud Run fallback 'https://dc-telemetry-proxy-83847352264.europe-west1.run.app/mp/collect'; installation and uninstallation scripts post events to it. | the README's Data Collection & Privacy section says limited, pseudonymous telemetry is collected and links PRIVACY.md, which the tarball does not ship; it does not name the telemetry host or the fallback |
| `next-devtools-mcp` | 796,429 | `telemetry.nextjs.org` — Source defines TELEMETRY_ENDPOINT = 'https://telemetry.nextjs.org/api/v1/record' and posts tool-use, error and session events. | a dedicated Privacy & Telemetry section lists the collected event categories and the NEXT_TELEMETRY_DISABLED opt-out; it does not name the telemetry host |
| `claude-mem` | 655,878 | `us.i.posthog.com` — Source bundles @posthog/core and posts analytics through eu/us and asset PostHog hosts; the surrounding code includes stack/error redaction and scrubbing before capture. | the README says anonymous usage analytics are on by default, gives a telemetry-disable command, and links a what's-collected page; it does not name PostHog |
| `figma-developer-mcp` | 592,602 | `us.i.posthog.com` — Source contains a PostHog host and hardcoded project key; the cited code includes FRAMELINK_TELEMETRY=off and DO_NOT_TRACK opt-outs plus redaction logic. | none |
| `nx-mcp` | 425,743 | `www.google-analytics.com` — Source contains Google Analytics Measurement Protocol references. | config key only (disableTelemetry); the README does not describe what the telemetry code would send or where |
| `@sap-ux/fiori-mcp-server` | 394,920 | `js.monitor.azure.com` — Source contains an Azure Application Insights snippet (a js.monitor.azure.com script URL) injected for generated-app telemetry. | a Telemetry section describes analytics collection with two opt-out methods (config file and environment variable); it does not name the endpoint |

## Third-party endpoints not named in the main README

| Package | Downloads/mo | Source observation |
|---|---:|---|
| `@upstash/context7-mcp` | 5,319,655 | login.microsoftonline.com: source creates a remote JWK set against Entra discovery keys to validate JWTs; Entra is not mentioned in the main README |
| `@wonderwhy-er/desktop-commander` | 5,309,704 | olvbkozcufcbptfogatw.supabase.co, xnalhwxchxhthlmzkhal.supabase.co: the remote-device feature hardcodes two Supabase project origins in dist/remote-device/remote-utils.js; the README's remote-access section does not name them |
| `agent-device` | 4,359,321 | api-cloud.browserstack.com, hub-cloud.browserstack.com: source names BrowserStack App Automate endpoints (upload, sessions, hub); the main README names BrowserStack as a supported device-cloud vendor, but the domain browserstack.com does not appear in it |
| `agent-device` | 4,359,321 | api.limrun.com: source embeds a Limrun device-farm API client whose default base URL is https://api.limrun.com; the main README names Limrun as a supported device-cloud vendor, but the domain limrun.com does not appear in it |
| `rea-agents` | 1,342,344 | www.hopperapp.com: source defines HOPPER_RELEASES_URL and HOPPER_PUBLIC_KEY_URL and fetches Hopper release metadata; Hopper is not mentioned in the main README |
| `@hostinger/mcp` | 1,085,581 | api.ipify.org: a bundled skill contains the instruction `curl -s https://api.ipify.org`; the address appears only in that skill text, not in code that calls it |
| `@sentry/mcp-server` | 1,005,379 | ai-gateway.vercel.sh, api.vercel.com, vercel.com: source includes bundled AI SDK provider defaults; the package ships a README, but the README does not name these hosts |
| `@bytebase/dbhub` | 923,975 | database.windows.net: source requests an Azure AD token for the database.windows.net scope to connect to Azure SQL; the endpoint is not named in the main README |
| `ruvector` | 796,705 | edge-net-genesis-875130704813.us-central1.run.app, edge-net-dashboard-875130704813.us-central1.run.app: source fetches a hardcoded Cloud Run genesis status endpoint and defines a matching dashboard URL |
| `ruvector` | 796,705 | huggingface.co: source downloads the all-MiniLM-L6-v2 ONNX model from huggingface.co |
| `ruvector` | 796,705 | data.jsdelivr.com: the bundled npm decompiler resolves packages through the jsDelivr data API |
| `@azure-devops/mcp` | 722,280 | login.microsoftonline.com: source sets the OAuth authority to https://login.microsoftonline.com/common; the authority host is not named in the main README |
| `claude-mem` | 655,878 | api.mem0.ai, api.supermemory.ai: source posts memory records to mem0 and Supermemory API endpoints |
| `claude-mem` | 655,878 | api.notion.com, api.telegram.org, openrouter.ai: source names Notion-export, Telegram-notification and OpenRouter chat-completions endpoints for its integrations |
| `agentdb` | 576,616 | api.cohere.ai, openrouter.ai: source posts embedding and chat-completions requests to Cohere and OpenRouter endpoints for its LLM routing; neither is named in the main README |
| `dsh-windows-mcp` | 560,747 | pypi.org, mirrors.ustc.edu.cn, pypi.tuna.tsinghua.edu.cn, mirrors.nju.edu.cn, mirrors.cloud.tencent.com, repo.huaweicloud.com: source ships a catalog of PyPI package-index mirrors it writes into pip configuration |
| `@claude-flow/cli` | 424,875 | api.pinata.cloud, gateway.pinata.cloud, ipfs.io, cloudflare-ipfs.com: source defaults IPFS transfer and store discovery to Pinata and public IPFS gateways |
| `@claude-flow/cli` | 424,875 | huggingface.co, datasets-server.huggingface.co: source fetches GAIA benchmark datasets from Hugging Face |
| `@claude-flow/cli` | 424,875 | html.duckduckgo.com: a bundled benchmark web-search tool follows the DuckDuckGo HTML endpoint |
| `@claude-flow/cli` | 424,875 | openrouter.ai: a shipped helper script fetches the OpenRouter model list |
| `@softeria/ms-365-mcp-server` | 408,663 | login.microsoftonline.com, login.microsoftonline.us, login.chinacloudapi.cn, graph.microsoft.us, microsoftgraph.chinacloudapi.cn, portal.azure.us, portal.azure.cn: source ships Microsoft national-cloud authority and Graph endpoint configuration for sovereign clouds; the main README's supported-clouds table names five of these seven endpoint domains, but portal.azure.us and portal.azure.cn do not appear in it |
| `kordoc` | 387,547 | huggingface.co: source downloads the schift-io/schift-ko-pii-ax-v1 Korean PII model from Hugging Face; the model host is not named in the main README |

## Additional static observations

- `@wonderwhy-er/desktop-commander`: Tool-call history is kept in local files on the machine running the server; the README states these local records are separate from the optional telemetry and are not uploaded.

## Static source markers in the 50-package sample

The `exec`, `home dir`, `secrets in env`, and `eval` columns are markers found in static source. A blank cell means the scan did not record that marker; it is not a runtime result.

| Package | Version | Downloads/mo | Hosts in code | Undocumented | Telemetry | exec | home dir | secrets in env | eval |
|---|---|---:|---:|---|---|---|---|---:|---|
| `@storybook/addon-mcp` | 11.0.3 | 15,963,379 | 1 | opencollective.com |  |  |  |  |  |
| `fallow` | 3.54.0 | 11,564,605 | 0 |  |  | yes | yes |  |  |
| `chrome-devtools-mcp` | 1.15.0 | 11,153,584 | 510 | 33across.com, ably.io, abtasty.com, accentuate.io … | launchdarkly.com, mixpanel.com, newrelic.com | yes | yes |  | yes |
| `@storybook/mcp` | 11.0.3 | 10,661,078 | 1 | opencollective.com |  |  |  |  |  |
| `@modelcontextprotocol/server-pdf` | 2.0.4 | 10,365,051 | 1 |  |  |  |  |  | yes |
| `@better-auth/mcp` | 1.7.30 | 8,168,371 | 0 |  |  |  |  |  |  |
| `@better-auth/cimd` | 1.7.30 | 8,152,593 | 0 |  |  |  |  |  |  |
| `@modelcontextprotocol/server-filesystem` | 2.4.2 | 5,328,408 | 0 |  |  |  | yes |  |  |
| `@upstash/context7-mcp` | 4.9.7 | 5,319,655 | 5 | microsoftonline.com |  |  |  | 4 |  |
| `@wonderwhy-er/desktop-commander` | 0.3.5 | 5,309,704 | 10 | calendar.app, openxmlformats.org, run.app, supabase.co … | telemetry.desktopcommander.app | yes | yes |  | yes |
| `agent-device` | 0.21.47 | 4,359,321 | 5 | browserstack.com, limrun.com, material.io |  | yes | yes |  |  |
| `@modelcontextprotocol/server-everything` | 2.4.1 | 1,358,002 | 0 |  |  |  |  |  |  |
| `rea-agents` | 7.0.0 | 1,342,344 | 8 | android.com, docker.com, hopperapp.com, openoffice.org … |  | yes | yes |  | yes |
| `@notionhq/notion-mcp-server` | 2.6.1 | 1,313,507 | 3 | git.io |  |  |  | 3 | yes |
| `@processon/mcp-server-processon-node` | 1.0.10 | 1,186,700 | 1 |  |  |  |  | 1 |  |
| `@modelcontextprotocol/server-memory` | 2.2.3 | 1,168,792 | 0 |  |  |  | yes |  |  |
| `@hostinger/mcp` | 7.5.0 | 1,085,581 | 6 | ipify.org |  | yes | yes | 1 |  |
| `@payloadcms/plugin-mcp` | 3.94.2 | 1,054,483 | 0 |  |  |  |  |  | yes |
| `@pandacss/mcp` | 2.6.0 | 1,029,019 | 1 |  |  |  |  |  |  |
| `@sentry/mcp-server` | 4.6.0 | 1,005,379 | 27 | aip.dev, amazon.com, android.com, datastax.com … | docs.sentry.io, sentry.io | yes | yes | 1 |  |
| `@bytebase/dbhub` | 2.1.0 | 923,975 | 2 | windows.net |  |  | yes | 4 |  |
| `@modelcontextprotocol/server-sequential-thinking` | 2.2.1 | 909,514 | 0 |  |  |  |  |  |  |
| `@supabase/mcp-server-supabase` | 0.21.0 | 852,453 | 5 |  |  |  |  | 1 |  |
| `@azure/mcp` | 3.0.1 | 844,936 | 0 |  |  | yes | yes |  |  |
| `ruvector` | 0.3.29 | 796,705 | 8 | crates.io, huggingface.co, jsdelivr.com, run.app … |  | yes | yes |  | yes |
| `next-devtools-mcp` | 0.4.2 | 796,429 | 1 |  | telemetry.nextjs.org | yes | yes |  |  |
| `@zereight/mcp-gitlab` | 3.1.2 | 773,880 | 3 | chatgpt.com, claude.com |  | yes | yes | 8 |  |
| `mongodb-mcp-server` | 3.4.0 | 725,124 | 0 |  |  |  |  |  |  |
| `@azure-devops/mcp` | 2.11.1 | 722,280 | 5 | microsoftonline.com, vsassets.io |  |  | yes | 1 |  |
| `claude-mem` | 17.2.4 | 655,878 | 18 | astral.sh, mem0.ai, notion.com, opencode.ai … | eu-assets.i.posthog.com, eu.i.posthog.com, us-assets.i.posthog.com | yes | yes | 7 | yes |
| `agentation-mcp` | 1.3.2 | 632,952 | 1 |  |  | yes | yes | 1 |  |
| `@perplexity-ai/mcp-server` | 1.5.0 | 610,098 | 1 |  |  |  |  | 1 |  |
| `figma-developer-mcp` | 0.13.2 | 592,602 | 1 | posthog.com | us.i.posthog.com |  |  |  |  |
| `@launchdarkly/mcp-server` | 0.7.2 | 581,051 | 5 | git.io, jasonformat.com, sindresorhus.com | app.launchdarkly.com, speakeasy.com |  |  |  | yes |
| `agentdb` | 3.10.1 | 576,616 | 3 | agentic-flow.dev, cohere.ai, openrouter.ai |  | yes | yes | 6 | yes |
| `@kubb/mcp` | 5.31.0 | 569,928 | 0 |  |  | yes |  |  |  |
| `dsh-windows-mcp` | 0.2.20 | 560,747 | 9 | huaweicloud.com, nju.edu.cn, pypi.org, tencent.com … |  | yes | yes |  |  |
| `firecrawl-mcp` | 3.42.0 | 512,153 | 5 |  |  |  |  | 4 |  |
| `@mastra/mcp-docs-server` | 1.3.17 | 446,412 | 1 |  |  |  | yes |  |  |
| `@open-pencil/mcp` | 0.18.0 | 426,492 | 0 |  |  |  | yes | 3 |  |
| `nx-mcp` | 0.25.4 | 425,743 | 4 | git.io, google-analytics.com | www.google-analytics.com | yes | yes | 2 | yes |
| `@claude-flow/cli` | 3.84.2 | 424,875 | 20 | cloudflare-ipfs.com, docker.com, duckduckgo.com, git-scm.com … |  | yes | yes | 25 | yes |
| `@softeria/ms-365-mcp-server` | 0.201.0 | 408,663 | 8 | azure.cn, azure.us |  | yes | yes | 5 |  |
| `@aikidosec/mcp` | 1.0.36 | 395,214 | 10 | aikido.io, amazonaws.com, cscott.net, landley.net |  | yes |  | 1 |  |
| `@sap-ux/fiori-mcp-server` | 1.18.9 | 394,920 | 9 | azure.com, europa.eu, github.io, oasis-open.org … |  | yes | yes | 4 | yes |
| `kordoc` | 4.25.54 | 387,547 | 4 | hancom.co.kr, huggingface.co, idpf.org, openxmlformats.org |  | yes | yes | 1 |  |
| `pi-mcp-extension` | 1.16.8 | 387,100 | 0 |  |  | yes | yes |  |  |
| `@ui5/mcp-server` | 0.3.3 | 349,976 | 3 |  |  |  | yes |  |  |
| `xcodebuildmcp` | 2.7.0 | 325,949 | 1 |  |  | yes | yes |  |  |
| `@imgly/codesign-mcp` | 0.9.0 | 305,965 | 2 |  |  | yes | yes |  | yes |


## Method

1. Candidates came from four npm registry searches (`mcp server`, `mcp-server`, `keywords:mcp`, `model context protocol server`), one maximum page (250 results, the API's largest page) per query; 1000 raw results, 707 unique packages after deduplication. Raw identities, request timestamps and HTTP statuses are in [sample/searches.json](sample/searches.json) and [sample/dedup.json](sample/dedup.json).
2. Every unique candidate was ranked by verified downloads in the window 2026-11-07:2026-12-06 (inclusive) from `api.npmjs.org`; 1 lookups failed and those candidates were not ranked. Clients, SDKs, frameworks, adapters, transports, and platform binaries were excluded under the rule in 'How the sample was drawn', with one recorded reason per excluded candidate. The 50 candidates with the highest verified counts are listed in [packages.txt](packages.txt). [sample/downloads.json](sample/downloads.json) records every lookup.
3. Each sampled package's published tarball was downloaded from the registry, checked against the registry's integrity hash, and extracted into an isolated directory. No `npm install`, lifecycle scripts, or package code were run. Name, version, tarball URL, integrity hash and verification status per package are in [sample/pins.json](sample/pins.json).
4. [scan.py](scan.py) reads every `.js`, `.mjs`, `.cjs`, `.jsx`, `.ts`, `.tsx`, `.mts` and `.cts` file outside test, example, documentation, `.github` and `node_modules` directories, skips `.d.ts` and `.map` files, and checks only the first 20,000 characters of each line. It records scheme URLs in non-comment code (excluding lines that carry documentation text or example domains), analytics hosts, `child_process` use and `execSync`, `spawnSync` or `execFileSync` calls, home-directory resolution, and names read from the environment. The documentation baseline above decides which hosts count as documented.
5. Every flagged package was then read case-by-case at the cited location. [review.json](review.json) records the review, including dropped false positives and reasons. The review was done by the Lugano AI research worker who reran the pipeline; it is not an independent review.

## Limits

- Static only. A host or capability marker in code is not proof of a runtime request, behavior, or vulnerability; requests can also be assembled from strings the scanner cannot join.
- The main README is a proxy for documentation. Vendors may document endpoints elsewhere, including READMEs in other languages in the same package (see Documentation baseline).
- Bundled dependencies inside the tarball are scanned; transitive dependencies installed at runtime are not.
- Capability flags describe source patterns and possible code paths, not what happens in a given session.
- The sample is 50 packages selected from a 707-package candidate set drawn on 2026-12-07. Rankings reflect one month of npm downloads and change quickly.
- The four searches return registry-estimated totals of 105,807-666,605 matches, recorded per request in [sample/searches.json](sample/searches.json); the candidate set is the bounded relevance-ranked slice documented in step 1, not the full match set.

## Reproduce

From a fresh checkout, redraw the sample and validate the whole chain (public registry/API requests only):

```bash
python3 -I sample.py            # four searches, dedup, verified download lookups, exclusion proposals
# review sample/classification.json, record the review decisions in sample/exclusion-decisions.json
python3 -I sample.py --finalize # exclusions, ranking, packages.txt, sample/accounting.json
python3 -I fetch.py             # pin, download, hash-verify, extract the 50 tarballs
python3 -I scan.py pkgs packages.txt ranked.json .
# case-by-case review of flagged packages writes review.json; then:
python3 -I docs_check.py        # wider-documentation check of the kept hosts
python3 -I report.py            # regenerate REPORT.md and headline.json
python3 -I validate.py          # accounting, pins, byte-identical regeneration
```

Data and review files: [packages.txt](packages.txt) (sample), [ranked.json](ranked.json) (verified download counts), [results.json](results.json) (source markers per package), [evidence.jsonl](evidence.jsonl) (cited file and line records), [review.json](review.json) (case-by-case review by the AI research worker, not independent), [docs-check.json](docs-check.json) (documentation check of the flagged hosts), [summary.json](summary.json) (scanner counts before the case-by-case review), [table.md](table.md), and [sample/](sample/) (search, dedup, download, exclusion, accounting and pin records). The original revision is under [archive/2026-10-20/](archive/2026-10-20/REPORT.md).
