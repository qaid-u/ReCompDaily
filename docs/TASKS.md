# ReComp: tasks

Do in order, except where a note below says otherwise. Each task is a vertical slice (UI to data, with tests) of at most ~400 changed lines. This is a limit, not an estimate: split any task that would exceed it. Requirements and ACs are in [PRD-lite.md](PRD-lite.md).

## Definition of Done [CONFIRM]
No template was available; replace this proposed list with the template's.
- [ ] Linked ACs pass, including negative and unauthenticated cases.
- [ ] Automated tests cover new logic; CI passes.
- [ ] Applicable NFRs are checked; UI changes work on a phone.
- [ ] New record types are included in the export (from T-06).
- [ ] No secrets or personal data in the repository or logs.
- [ ] Diff is reviewed and within the size limit; docs are updated.
- [ ] Deployed and smoke-tested.

## Tasks
| ✓ | ID | Slice and outcome | FR / US (checks) | After |
|---|---|---|---|---|
| ☐ | T-01 | **Setup + CI:** first verify hosting, storage, free AI (text, image, quota, data terms) and confirm the §7 stack; then deploy a skeleton with CI. **Gate:** before any real data, turn on the Vercel model-training opt-out and confirm it (owner has judged the AI provider's use terms acceptable); verify single-project routing, temporary filesystem, free quota, image + strict schema, local-dish quality and cold starts. A failure reopens that choice (PRD §7). | Enables US-001–010; NFR-003 | none |
| ☐ | T-02 | **Auth (deferred):** sign-in and sign-out for the one owner; data and AI access denied by default. | FR-001; US-001 | T-01 |
| ☐ | T-03 | **Targets/settings:** inputs, calculation, overrides, day toggle. Needs approved formula and examples. | FR-002–004; US-002 | T-02 |
| ☐ | T-04 | **Manual log, create/read:** items and code totals. | FR-005, FR-007; US-003 (AC-009, 012, 013; NFR-007) | T-03 |
| ☐ | T-05 | **Manual log, update/remove:** recalculation and retained removal. | FR-005–007, FR-011; US-003 (AC-010–013; NFR-006) | T-04 |
| ☐ | T-06 | **Export/backup:** owner download of all record types so far: entries (including hidden), target inputs and history, day types. | FR-006, FR-019; US-009 (NFR-006) | T-05 |
| ☐ | T-07 | **Today dashboard:** totals against the day's targets. | FR-007, FR-008; US-004 | T-06 |
| ☐ | T-08 | **AI text, happy path:** draft, validation, edit, confirm. Not for real use until T-09. | FR-007, FR-009, FR-011, FR-012; US-005 (AC-017, 019, 020, 022, 023; AC-010; NFR-002, 004) | T-07 |
| ☐ | T-09 | **AI safeguards:** timeout, manual fallback, daily cap. | FR-013, FR-014; US-005 (AC-018, 021, 023; NFR-003) | T-08 |
| ☐ | T-10 | **AI photo:** reuse review and safeguards; discard photo. | FR-010–014; US-005 (AC-017–023; NFR-001, 004, 005) | T-09 |
| ☐ | T-11 | **Saved foods:** save, pick or exact match, independent edits, zero AI calls; add saved foods to export. | FR-015, FR-016, FR-019; US-006; AC-034 | T-10 |
| ☐ | T-12 | **History:** past days and permitted corrections. | FR-004, FR-017; US-007 | T-11 |
| ☐ | T-13 | **Weight trend:** log, correct, 7-day mean; add weights to export. | FR-018, FR-019; US-008 (AC-031–034) | T-12 |
| ☐ | T-14 | **PWA/offline polish:** install and offline notice; no cached data view or queue. Check both phones; run a final export and retention check. | FR-019, FR-020; US-010; US-009 (NFR-006–008) | T-13 |
| ☐ | G-01 | **Design and game progress** (owner, 2026-11-28; added out of order): the Figma design on the built screens, plus streak, XP, levels and badges worked out from stored records. | FR-021; US-011 (AC-040–042) | T-06 |

**G-01 (2026-11-28):** built as one task, over the ~400-line limit. Owner-approved: streak, XP and levels, badges; rewards for logging and for all four values within the FR-021 ranges; no migration; built screens only; the Nunito font package. The progress comparison on Today also covers the remainder-or-excess part of FR-008; T-07 stays unticked until it is checked against AC-014–016. API: `GET /api/v1/progress`. No new record type, so the export is unchanged. Not tried on a phone or with a screen reader.
| ☐ | G-02 | **Sakuga controls, phone polish and daily-use features** (owner, 2026-11-28; added out of order): the eleven controls, loading bars, offline notice, history, weight log, meal rating and repeat. | FR-004, FR-017, FR-018, FR-022, FR-023; parts of FR-020 | G-01 |
| ☐ | G-03 | **History month view** (owner, 2026-11-29; added out of order): a month grid that marks logged and gym days. | FR-024; US-007 (AC-043, AC-044) | G-02 |

**G-02 (2026-11-28):** built as one task, far over the ~400-line limit. Owner-approved: the Sakuga files; past days, repeat, weight log (with FR-018 as now written) and meal rating; migration `0007` (`weight_log`, `meal.rating`) for local use; the loading bar at app start. API: `GET /api/v1/weights`, `PUT /api/v1/weights/{date}`, `PUT /api/v1/meals/{id}/rating`; the export is now version 2. **Parts of T-12 and T-13:** adding a meal to a past day is not built, and AC-029 to AC-033 were not checked one by one, so both stay unticked. T-14's offline notice is built; installing was not tried. `0007` has not been applied to Supabase.

**G-03 (2026-11-29):** about 550 changed lines, over the ~400-line limit, mostly the screen and its tests. Owner-approved: a month view opened from History, Monday first, marking logged and gym days, with no target judgement and no Google Calendar sync. No migration, dependency or new record type. API: `GET /api/v1/calendar/{YYYY-MM}`. AC-043 and AC-044 have automated tests. Tried in the built-in browser at 375 and 320 px with fake records, not on a phone, with a screen reader, by keyboard or at 200% text. At 320 px a day cell is about 38 × 44 px. Not deployed. Unauthenticated checks are deferred with sign-in.

**T-08 (2026-12-06):** built, text only, in one go (over the ~400-line limit). Provider: Gemini free tier, `gemini-3.5-flash-lite`, called with plain HTTPS from the standard library (no new dependency, no retries, 30 s timeout, key in a header). API: `POST /api/v1/estimates` with `{"text"}` (1 to 500 characters) returns `{"items": [... , "flagged"]}`; it saves nothing, and the screen totals the draft. Output is checked as FR-012 and PRD section 7 say (at most 20 items, bounds, no NaN or Infinity, extras dropped, numbers read as Decimal); an item more than 25% off 4P + 4C + 9F is flagged. `AI_DAILY_CALL_LIMIT=0` turns it off; the cap came with T-09 (below). Automated tests use `FakeProvider`. One live call with a made-up meal returned a usable draft; response time (NFR-002), image input and accuracy on local dishes were not measured. The backend tests that need a database were not run in this session (no `TEST_DATABASE_URL`). AC-023 is deferred with sign-in. Free-tier input may be used by Google to improve its products, so fake or non-sensitive meals only; the screen says so. T-08 stays unticked.

**T-09 (2026-12-06):** built, in one go. Owner-approved: migration `0008` (`ai_daily_counter`, `ai_usage_log`, row level security on, no policies), a cap of 20 calls a Malaysia day resetting at midnight. A call is reserved with one atomic upsert in Postgres and committed before the provider is called; it is never refunded, so failures count. At the cap, or if the database cannot say, no call is made (`429 ai_cap_reached`, `503 ai_unavailable`); the screen gives the reset time and leaves manual entry open with the typed text kept. Each call has one usage row (time, provider, model, status, latency, tokens, error code; no text or output). Timeout was 30 s and no retry from T-08; the screen now says so. **Not run:** the tests that need Postgres (`test_ai_usage.py`: 50 parallel requests against a cap of 20, the log columns, row level security, the refused downgrade) and migration `0008` itself, because no `TEST_DATABASE_URL` was available. `0008` has not been applied to Supabase. AC-023 is deferred with sign-in; billing setup (NFR-003, TH-04) is checked by hand, not by code. T-09 stays unticked.

**T-02 deferred (owner, 2026-11-26):** the sign-in code was deleted so the rest of the app can be built first. The last version (Google Authenticator codes) is in commit `e3b0193` on branch `t-02-google-sign-in`. Meanwhile:
- Later tasks no longer wait for T-02. Their unauthenticated checks (the `(U)` ACs) and the Definition of Done's "unauthenticated cases" are deferred with it, and are not met.
- No deployment and no real data until sign-in is back and those checks pass. **Changed for deployment only (owner, 2026-11-28):** see "Private deployment" below. Real data still waits. This also defers the Definition of Done's "Deployed and smoke-tested".

**T-03 (2026-11-26):** the formula and macro rules in [TARGETS.md](TARGETS.md) are approved. T-03 is split to keep each part within the size limit: (a) calculation, (b) storage, API, overrides and day type, (c) screens. All three parts have code and automated tests. The screens use native controls (no Sakuga effects, pending S-01) and the proposed PRD §10 colours, and the navigation lists only Today and Settings. They were tried in a local demo at a 375 px browser size, not on a phone, with a screen reader or at 200% text. The offline banner waits for T-14. Migration `0005` has not been applied to Supabase. The owner also confirmed: new targets apply from today and past days keep theirs (FR-003); past days can be toggled (FR-004).

API: `GET` and `PUT /api/v1/targets` (a save sends the inputs and every override that should apply; leaving one out resets it), `GET /api/v1/days/{date}`, `PUT /api/v1/days/{date}/day-type`. Future dates are refused.

**T-04 (2026-11-27):** built in two parts, (a) storage and API and (b) screens. Both have code and automated tests; each is over the ~400-line limit. Owner-approved: the browser makes the meal ID; an entry gets the server's time when saved (past dates wait for T-12); at most 20 items; `APP_TZ` must be `Asia/Kuala_Lumpur`. Migration `0006` has not been applied to Supabase. AC-013 is deferred with sign-in. NFR-007 was checked by automated test and a reload in the local demo, not on two phones.

API: `POST /api/v1/meals` (201 when stored, 200 when the same save is sent again, 409 when the ID has other content), `GET /api/v1/days/{date}/meals`.

**T-05 (2026-11-28):** built in four parts: (a) API, (b1) edit screen, (b2) removal, (c) draft totals and quantity scaling. All have code and automated tests; (b1) is over the ~400-line limit and (a) is at it. Owner-approved: removal asks first and has no restore; only saved items scale, until a calorie or macro value is typed (FR-011); the browser makes the IDs of added items. Added while building: an item whose unit differs is not scaled. No migration. The screens can edit only today's meals; past days wait for T-12. AC-013 is deferred with sign-in, and removed records reach the export in T-06.

API: `GET`, `PUT` and `DELETE /api/v1/meals/{id}`. `PUT` sends the whole item list (422 for a bad list, or an ID of another meal's item); `DELETE` only marks the meal removed (204, also when repeated). A missing or removed meal is 404, except for repeating its removal.

**T-06 (2026-11-28):** built in two parts, (a) API and (b) Settings screen. Both have code and automated tests. Owner-approved: one JSON file (format in [DATA-MODEL.md](DATA-MODEL.md)), not encrypted, with no import or restore; database dumps are a separate task (B-01). Saved foods and weights join the export in T-11 and T-13, so AC-034 is not fully met yet. No migration. AC-036 is deferred with sign-in. Downloading was not tried on either phone or from an installed app.

API: `GET /api/v1/export`.

**Review of T-04 to T-06 (2026-11-28):** two model reviewers that had not seen the build, one for the backend and one for the screens; no person has reviewed the code. Fixed, with tests: values saved unscaled for number forms the browser could not read; a late save replacing newer typing; a save failing unreported after leaving its screen; `0005` and `0006` downgrades able to drop a record saved while they ran; a server error for some hand-made numbers; lost keyboard focus; one test that could not fail; one misleading comment. Left open: whether a screen reader announces the success messages on Today; whether the web server logs database details when a request crashes (check before real data). The fixes themselves have not been reviewed. T-04 to T-06 stay unticked.

**Private deployment (owner, 2026-11-28).** Vercel project `recompdaily` (Hobby) at `https://recompdaily.vercel.app`, from [vercel.json](../vercel.json): two services, the app at `/` and FastAPI under `/api`, function region `sin1`. **Vercel Authentication covers all deployments, the production address too**; it was set before the first deploy. Checked without a login on all three of the deployment's addresses: pages and API `GET`s redirect to Vercel's login and a `PUT` gets 401; no bypass secret exists. The only setting added is `APP_ORIGIN`. **Not checked:** the app behind the login, API routing there, cold starts, and the database, which is not connected until the owner adds `DATABASE_URL` and runs the migrations. This is Vercel's protection, not the app's sign-in: TH-02, the `(U)` checks and T-01's terms checks (including the model-training opt-out) are still open, so **fake data only**. T-01 and T-02 stay unticked.

## Before real data
**B-01: database backups** (owner, 2026-11-28; split from T-06; PRD §7 and TH-07). Encrypted `pg_dump` to the owner's computer, weekly and before migrations; keep the last 8; store the recovery key apart; restore into an empty database and match counts and totals, removed entries too, before real use and then quarterly. Propose the encryption tool first. The owner enters the database password; it never goes into chat or the repository. **Must pass before real data.**

## Spike
**S-01: Sakuga effects** (after T-01, before any Sakuga control is used; PRD §10). Owner-approved: read `button.js` and `toggle.js`, including the embedded core; patch only vendored copies in this repo, leaving `~/refs/sakuga-vfx` unchanged. Check: no network calls; Off and Low; success-only save effect; effect budget, 0 frames at rest and hidden-tab cancel; reduced motion; canvas `aria-hidden`; contrast; React 19 wrappers; both phones and screen readers. Record each pass or fail and any patches. If Low or success-only effects cannot be done cleanly, report it and propose native controls.

**S-01 results (2026-11-28).** Reviewed: the shared core and the code of all eleven controls; the served files equal commit `c3dabb1`. Checked in the Claude desktop app's built-in browser at phone sizes, **not on a real phone, with a screen reader, by real touch, or frame by frame**.
- **Pass:** no network calls, storage or `eval` found; no outside requests seen; effects canvas is `aria-hidden`; works with React 19 through typed wrappers; no sideways scroll at 320 and 375 after the fix below; check lands only after a confirmed save (stand-in test).
- **Needed a page-layout fix:** each button's back canvas reaches 160 px past it, which widened the page to 534 px on a 390 px screen and pushed the bottom bar off it. `#root { overflow: clip }` contains it.
- **Fail:** the shared clock asks for a frame every refresh while any control is on screen, so "0 frames at rest" is not met (battery use not measured). The primary button's burst plays on press, also when the save then fails. The canvas colours (including pink accents) and Japanese lettering do not follow the app's CSS colours.
- **Accessibility gaps:** the Sakuga text field cannot expose "invalid" or an error description from inside, so it is used only for item names; radio, slider and field errors are shown beside them. It has no decimal keypad or read-only state.
- **Not checked:** reduced motion in a real browser, keyboard use of each control, contrast of every drawn state, the Low effects level (not built).
- **Layout overrides (effects untouched):** the switch's large margin and the tooltip's top margin were reduced; navy is used for selected radio dots and stars.

**Backup:** from T-06, download an export before relying on real records; it is manual and has no restore/import. Any later task that adds a record type must add it to the export. AC-034 is fully met once all record types are covered.
