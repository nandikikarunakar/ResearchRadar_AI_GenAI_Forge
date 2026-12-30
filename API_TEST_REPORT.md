# API verification

All 20 application endpoints exercised. Local status measures routing, validation and the described behaviours. Gemini success bodies used an isolated test transport. Live content, correctness and model access remain BLOCKED.

| Method | Endpoint | Local status | Evidence |
| --- | --- | --- | --- |
| GET | /api/health | PASS | Key flag absent in clean package. Missing key tested. |
| GET | /api/ready | PASS | Storage query, injected failure 503 and recovery 200. |
| GET | /api/research/categories | PASS | Six categories returned. |
| GET | /api/research/latest | PASS | Live feed, all six filters, page 2 and oldest order. |
| GET | /api/research/search | PASS | Live queries below, validation 422 and simulated timeout 504 with retry. |
| GET | /api/research/picks | PASS | Three live selected papers. |
| POST | /api/auth/profile | PASS | Signed-in owner only. Rejected blank names, stale edits, cross-account submission and unauthenticated requests. Name persisted after login. |
| GET | /api/auth/me | PASS | Guest, logged-in user, usage and revoked session. |
| POST | /api/auth/register | PASS | 201 creation, 409 duplicate, invite and input checks. |
| POST | /api/auth/login | PASS | Valid session, old password rejection and throttling. |
| POST | /api/auth/logout | PASS | Cookie invalidation and cross-tab logout. |
| POST | /api/auth/recover | PASS | Recovery rotates the code and invalidates previous sessions. |
| GET | /api/library | PASS | 401 guest, owner-only records, private cache policy. |
| POST | /api/library/save | PASS | Repeated saves keep a single paper. Invalid URL rejected. |
| POST | /api/library/copy | PASS | Repeated import preserves saved notes. |
| POST | /api/library/remove | PASS | Owner removal succeeds. Other user receives 409. |
| POST | /api/library/note | PASS | Write, edit and clear. Stale or non-owner writes return 409. |
| POST | /api/ai/understand | PASS | SDK transport and missing-key 503 verified. Live generation BLOCKED. |
| POST | /api/ai/summarize | PASS | SDK transport and missing-key 503 verified. Live generation BLOCKED. |
| POST | /api/ai/chat | PASS | SDK transport and missing-key 503 verified. Live generation BLOCKED. |

## New calendar checks

Both latest and keyword feeds accept a day and a zone (IST or UTC). The UI defaults to IST. For compatibility, API requests and old date links that omit the zone retain UTC. A day in India starts at 18:30 UTC on the previous date. The server converts the range before sending it to arXiv and returns the original timestamp. The profile includes the next reset instant in Unix seconds. Verified day-only and combined Machine Learning searches with real arXiv records. See [header checks](qa/evidence/header.json).

## Live arXiv captures from the previous audit

The local server contacted arXiv. Each repeated request returned equal JSON. Publication dates were ordered where applicable. Each nonempty row had authors, title, abstract, subject and matching arXiv link. For the empty search, zero results was expected. Categories are broad subject mappings and may include cross-listed papers. Topic buttons were checked for search navigation separately.

| Feed | Arguments | Papers | First ID | Initial ms | Cached ms |
| --- | --- | --- | --- | --- | --- |
| latest | Default | 10 | 2612.47191 | 3961 | 3.1 |
| picks | Default | 3 | 1706.03762 | 3027 | 1.3 |
| search | q=Artificial Intelligence | 10 | 2612.47187 | 3436 | 1.7 |
| search | q=Machine Learning | 10 | 2612.47187 | 3144 | 1.9 |
| search | q=Space Technology | 10 | 2612.46642 | 3395 | 2.1 |
| search | q=Satellite Communication | 10 | 2612.47128 | 2826 | 2.4 |
| search | q=Space Debris Detection | 10 | 2612.40472 | 2993 | 1.8 |
| search | q=Robotics | 10 | 2612.47174 | 3207 | 1.6 |
| search | q=Quantum Computing | 10 | 2612.47183 | 3057 | 2.4 |
| search | q=Medical Imaging | 10 | 2612.47157 | 4038 | 1.7 |
| search | q=Renewable Energy | 10 | 2612.45550 | 3218 | 2.1 |
| search | q=Natural Language Processing | 10 | 2612.46697 | 3637 | 2.7 |
| latest | category=ai | 10 | 2612.47191 | 3360 | 2.7 |
| latest | category=cs | 10 | 2612.47190 | 3797 | 1.6 |
| latest | category=health | 10 | 2612.47174 | 3526 | 2.7 |
| latest | category=science | 10 | 2612.47185 | 3455 | 3.0 |
| latest | category=security | 10 | 2612.47153 | 2691 | 2.3 |
| latest | category=robotics | 10 | 2612.47174 | 3475 | 4.2 |
| search | q=author: Ashish Vaswani | 10 | 2610.38095 | 2887 | 2.4 |
| search | q=Machine Learning, category=ai | 10 | 2612.47187 | 3249 | 1.9 |
| latest | page=2 | 10 | 2612.47176 | 3248 | 1.3 |
| latest | sort=oldest, category=robotics | 10 | cs/9811019 | 3322 | 1.4 |
| search | q=xqzzneverfound1234zxy | 0 | None | 2671 | 1.5 |

## Failure handling

The isolated provider tests cover 400, 401, 403, 404, 429, 500, 502, 503, 504, transport timeout, connection error, empty text and invalid JSON. A malformed request does not consume a daily AI attempt. A valid provider attempt can consume one even if the provider fails. The browser also exercised malformed research results, cancellation, offline recovery and a failed chat followed by retry.

[Live evidence](qa/evidence/live.json) · [Automated cases](qa/evidence/checks.json) · [Provider tests](backend/tests/test_reliability.py) · [SDK tests](backend/tests/test_api.py)
