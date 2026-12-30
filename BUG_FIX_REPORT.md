# Defect register

17 defects identified and fixed in the reviewed project. Zero known unresolved code defects from this register. Live provider and platform checks are tracked separately. Four failures were exercised against the original UI. Other entries came from tracing the original code and testing the repair. No severity rating is inferred for untested systems.

| ID | Severity | Observed failure or code path | Change | Verification | Result |
| --- | --- | --- | --- | --- | --- |
| 1 | Medium | The initial ZIP used a fixed SS label without a click handler. | Use the signed-in account and an editable display name that updates the initials. | Sign in, switch from SS to RP and sign out in header.py | PASS |
| 2 | Low | The calendar icon looked actionable but displayed only the date. | Add a date picker and submit the UTC day to arXiv. | Live day and keyword searches and both clear controls | PASS |
| 3 | Low | An empty search could appear to do nothing. | Focus the input and explain what to enter. | Browser validation in header.py | PASS |
| 4 | High | Switching reader tabs destroyed a private note draft. | Keep the editor mounted and confirm discard on close. | Switch, Escape, save and refresh in browser.py | PASS |
| 5 | High | The one-time recovery code could be dismissed accidentally. | Require confirmation before closing the code view. | Escape with dismissal kept the same code | PASS |
| 6 | Medium | Two rapid save clicks issued two writes. | Protect each paper while a request is pending. | Two activations, one POST | PASS |
| 7 | Medium | Search and category state disappeared on refresh or navigation. | Encode view, query, filter, page and sort in the fragment. | Back, Forward, refresh and route unit tests | PASS |
| 8 | Medium | An incomplete 200 payload looked like an empty feed. | Validate API results and offer a retry. | Malformed feed and retry in browser.py | PASS |
| 9 | Medium | Repeating the failed search could leave an unchanged error. | Explicitly retry the identical query. | Identical search after interruption in recovery.py | PASS |
| 10 | Medium | Retrying chat cleared a different new question. | Retry the original question directly. | Preserved Next draft in browser.py | PASS |
| 11 | Medium | Invalid AI bodies could consume the daily allowance. | Check the body before recording usage. | test_budget_does_not_charge_invalid_body | PASS |
| 12 | Medium | Provider authorization, model and timeout failures were conflated. | Map failures to safe status codes and messages. | 13 injected cases in test_gemini_failures | PASS |
| 13 | Medium | An existing build could stay stale after source changes. | Check the source fingerprint and rebuild on drift. | Clean launch, fingerprint drift and served bytes | PASS |
| 14 | Medium | A second launch could open an old process on the same port. | Refuse occupied port with instructions. | Second launcher rejected on port 8000 | PASS |
| 15 | Medium | Cached reads waited behind unrelated remote work. | Read valid cached results before taking the provider lock. | test_cached_calls_do_not_queue | PASS |
| 16 | Low | Topic searches inherited an unrelated oldest-first setting. | Reset sorting for global topic searches. | Global topic resets sorting in recovery.py | PASS |
| 17 | Low | Author searches did not support a dedicated author field. | Map the author prefix to the arXiv author field. | Live result included Vaswani and UI restored the search | PASS |

Critical 0 · High 2 · Medium 11 · Low 4

Additional safeguards cover startup configuration, auth changes in other tabs, compact reader layouts, rendering failures, API cancellation and simple math in abstracts. The 2.1 release retains the visual style and adds one display-name column through a forward migration.

[Before switching back to a lost draft](qa/evidence/before-note.png) · [Repaired note workflow](qa/evidence/saved-note.png) · [Retry screen](qa/evidence/offline-retry.png)
