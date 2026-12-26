# Mobile contract v1 · 接口与隐私边界

## A local integration target

The React client calls same-origin REST endpoints under `/api/v1`. A single Python 3.12 / FastAPI process hosts local stand-ins for the dialogue, station booking and rights services. PostgreSQL 16 stores expiring test sessions. Valkey 8.1 caches the fictional public station catalogue for 900 seconds, keyed by local date. An empty cache falls back to a deterministic fixture. The app never calls a language model, employer, staff console, external map or telephony service. There is no vector search in this client.

Start with [the OpenAPI snapshot](openapi.json). The development server serves the same document at `/api/v1/openapi.json`. All times are timezone-aware. Times for visits are rendered in UTC+8. Error responses have only `code` and `message`, without copies of submitted values.

| Operation | Endpoint relative to the API root | Client expectation |
|---|---|---|
| Resume on page load | GET /continuity | No cookie or expired session returns JSON null and the consent screen |
| Consent | POST /agent/sessions | Returns only `session_id` in JSON and a separate HTTP-only cookie |
| Answer or ask | POST /agent/sessions/{session_id}/messages | `text` in. `reply`, `quick_replies`, `progress` and `actions` out |
| Refresh snapshot | GET /me | Current revision, candidate, synthetic display labels, interaction history, progress, booking, next prompt and choices |
| Correct | PATCH /me | `field` and a validated fixture `value`. Previous dialogue is cleared |
| Pause or resume | POST /me/handoff or /me/resume | Register a simulated request or return to the previous stage |
| Public schedule | GET /stations | Requires an active completed or booked profile. Three invented stations with quotas, slots, distances and route hints |
| Reserve | POST /bookings | `station_id` and an exact `slot_start`. Creates an appointment UUID |
| Change | PUT /bookings/{booking_id} | Replacement within one transaction. A stale or identical choice leaves the old booking intact |
| Cancel | DELETE /bookings/{booking_id} | Releases this test appointment. The seven answers remain |
| Copy | GET /me/export | Downloadable JSON, no credential or session ID |
| Withdraw | DELETE /me | Idempotent removal, cookie expiry and local wipe |
| Event sink | POST /mock/receipts | Loopback event receiver with timestamp, signature and event deduplication |

## Consent and data

A valid start includes explicit JSON boolean `accepted: true`, the exact version `2026.12-demo.1`, an ISO 8601 `consent_at` within five minutes of server time and a short public `source_channel`. Absent or invalid link labels fall back to `direct` in the client. The server rejects malformed channels. The displayed refusal path never submits a consent request. It opens a fictional local phone panel.

The seven collection keys in order are `name_token`, `birth_ym`, `area_text`, `job_type`, `has_ebike`, `start_text` and `experience_text`. An answer of “不确定” counts as a collected bike answer with a null value. Only fixed demo aliases can be selected. Each alias gets an opaque mock value. There is no real name or phone in the fixture. Phone stays null and health certificate defaults to unknown. Age checks have month precision only. An underage test case clears collected answers, removes a booking if present and returns `end_minor`. Month precision cannot establish the exact date of a person's birthday. This demonstration never decides who is hired or rejected.

A session cookie is HTTP-only, SameSite Strict and scoped to the API. HTTPS adds the Secure flag. The database holds a digest of the credential. A session ID alone cannot authenticate requests. Server expiry is 24 hours from creation. Expired rows stop authorizing immediately and the running worker sweeps them about every 15 seconds. Data in stopped Docker volumes remains until the service starts again. Explicit withdrawal physically deletes the row, its outbox and receipts by foreign-key cascade.

### Retries and visibility

- Changes to a live record include `X-Revision` from the latest snapshot and a fresh UUID in `Idempotency-Key`. The browser reuses that UUID on a retry. The server locks the row, checks the last operation and revision, then commits the new snapshot and events together.
- A repeated last operation of the same type and key returns current state without applying it twice. Older revisions return 409. The H5 reloads the current state so the user can review a stale action. Keys must be unique per intent.
- One pending action lives in memory. An online event or retry timer retries it. Confirmed records survive page refresh. This is not an offline database. Closing the tab discards unsent drafts. The first session request is recoverable when its cookie has arrived. If the very first response is lost before the cookie arrives, an unreachable empty fixture can remain until expiry.
- No applicant data is written to Web Storage, Cache Storage or IndexedDB. Responses use `no-store`. Withdrawal clears in-memory data, aborts work and notifies other open tabs through BroadcastChannel where available. Saved copies are under the user's control.
- Only the current page may request microphone access. No remote dictation fallback or automatic model upload is used. A supported, preinstalled on-device zh-CN language pack is required. The transcript becomes an editable draft. Text and quick replies remain available.

## Event boundaries

The six names are `candidate.created`, `candidate.updated`, `candidate.completed`, `booking.created`, `booking.cancelled` and `handoff.requested`. Events carry an event ID, a type and a synthetic candidate ID. The local worker posts JSON to its own loopback endpoint with `X-Event-Time` and `X-Signature`. The signature is `sha256=` plus the hexadecimal HMAC-SHA256 of the ASCII Unix timestamp, a dot and the exact body bytes. The receiver checks a 300-second window, compares signatures and matches the original event. A unique event ID prevents duplicate receipts. Failed delivery retries with bounded backoff. No URLs or signing material are provided to the frontend.

## Replace the fixtures deliberately

- **Dialogue** supplies the contract reply and progress. The H5 retrieves its richer display state from /me. An integrator should map policy references and disclaimer text to `Bubble.policy`. The demo responds from four internal sections and redirects unknown topics to a person. No information reaches any external model.
- **Appointments** supply validated availability, reservation, release, map, and virtual-line actions. Quotas and distances here are examples. There is no cross-candidate capacity allocator or geolocation. The demo shows route steps and a simulated local call, with no real number to dial.
- **Rights** supply session, consent, corrections, handoff and erasure. The browser never calls staff-only vault detokenization. No staff JWT, plaintext name, phone, model key, real audit store or human-review system is bundled. Any production identity mapping, decision, legal text, retention configuration or transfer of private materials remains upstream.
