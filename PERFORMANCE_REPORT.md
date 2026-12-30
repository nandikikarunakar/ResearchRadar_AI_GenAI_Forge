# Measured performance

Linux, Python 3.12, Node 24 and headless Chromium. These are individual QA observations. They do not predict every laptop, network, interaction or production load.

| Measurement | Observed | Scope |
| --- | --- | --- |
| Dashboard shell | 373.4 ms | Browser navigation to visible search form, local server and captured feeds. Under 2 s here. |
| Open reader | 62.4 ms | Click through visible dialog, under 200 ms in this sample. Excludes generation. |
| Initial arXiv request | 3249 ms median | 23 distinct queries in the earlier audit, including network and server pacing. |
| Immediately repeated request | 2.1 ms median | 23 identical responses served from cache. |
| Machine Learning search | 3115.34 ms | Separate in-process measurement from the earlier audit. |
| Outbound HTTP portion | 3033.18 ms | Timed actual arXiv HTTP call within that search. |
| Remaining time | 82.16 ms | Includes client setup, parsing, validation, test harness and routing. |
| In-process repeat | 2.13 ms | One HTTP call for both requests. |
| Production build | 1.49 s | Vite output. JavaScript 88.24 kB gzip and CSS 8.03 kB gzip. |
| Time to Gemini answer | BLOCKED | No fresh provider key. |

Cache hits bypass the arXiv request queue. Cache capacity is 64 entries with a 10-minute lifetime. Outbound requests are serialized and paced 3.1 seconds apart. Obsolete searches are cancelled in the browser. Per-paper save and tutor guards suppress duplicates. The reader reuses successful explanations in memory. Hashed assets have immutable caching and HTML is revalidated.

Load testing, long-running heap profiling and native Windows timing are NOT TESTED. The timing sample does not measure every click. [Timed request](qa/evidence/timing.json) · [Browser timing](qa/evidence/browser.json) · [Build output](qa/evidence/checks.json)
