# ReComp: PRD-lite (draft, 2026-11-25)

## §1 Problem & users

**User:** one person (me), in Malaysia, aiming for body recomposition.

**Problem:** I need to know whether what I eat on gym and rest days matches my targets. Recording meals competes with daily life: usually 3 varied meals a day, with time for careful measurement only sometimes. Without a record, I can't check intake or relate it to bodyweight.

### Confirmed
- **Workaround:** I type what I ate to an AI and have it count. I haven't tracked lately.
- **Input and accuracy:** rough input is the norm and estimates are acceptable; closer input (I own a food scale) when I have time.
- **Targets:** they differ between gym and rest days. The system should estimate them from my weight, height and other relevant factors.
- **Reuse:** food data must be kept and reused when a meal looks the same.

### Assumptions
- **Why existing trackers may not fit:** searching item by item may be too slow, and local or mixed dishes may be poorly covered. Neither is validated; I haven't named a tracker I tried or rejected.
- **Other target factors (proposed):** age, sex, daily activity, gym frequency, duration and intensity, and desired rate of fat loss; body-fat percentage if known. Results are starting estimates, not medical advice: show the inputs, allow overrides, and review against the bodyweight trend.
- **Is AI needed?** Not for target calculation (an established formula can do it), totals, target comparison, trends or repeat meals. A food database plus weights could cover known foods, probably more consistently, but with more manual matching. AI's likely value is turning a new description or photo into editable items and portions. Order of preference: saved meal, then AI estimate, always editable. A photo alone can't reliably show weight, oil, sugar or hidden ingredients.

### Data sensitivity
Personal, health-adjacent: food, bodyweight, height and other target inputs, targets, gym/rest pattern, and timestamps. Photos may also capture faces or places.

## §2 Constraints

### Confirmed
| Area | Constraint |
|---|---|
| Budget | RM0 preferred (AI + hosting) |
| Timeline | Hobby, solo; ship as fast as possible |
| Skills | FastAPI, Laravel, React, Flutter |
| Hosting | Plan: Vercel Hobby (free) |
| Product | Installable, phone-first PWA; I have both Android and iPhone |
| Logging | Photo or text; estimates items, portions, calories, protein, carbs, fat; editable |
| Views | Daily totals vs targets; bodyweight trend optional |
| Connectivity | Online only; offline use is out of scope |
| Targets | System-estimated from weight, height and other relevant factors |
| Day type | Daily gym/rest toggle; an untouched day defaults to rest |
| Privacy | Avoid third-party sharing where possible; a free AI tier is acceptable, including the training-use risk raised in questions |
| Retention | Photos may be deleted; food data must not be |
| Track | **Full** (my preference) |

**Track and upgrade trigger:** no track template exists. Proposed meaning of Full (assumption): complete PRD covering requirements, data, privacy, risks and acceptance criteria, with phased delivery so a small first release isn't delayed. Full is the top track, so there is no further upgrade. Revisit scope and privacy if another user is added, the app becomes commercial, or it must cost more than RM0.

### Assumptions
- Free AI and storage tiers can handle about 3 new meals a day, plus retries and corrections.
- Records are stored online, so both phones see the same data.
- A photo is deleted after a successful estimate. Deleting it here doesn't guarantee the AI provider deletes its copy.
- "Food data must not be deleted" means no automatic expiry or loss, so backup or export is needed. I can still correct entries.
- Browser storage on the phone shouldn't be the only copy.

### Unknowns
- Is RM0 a hard limit? Target date and weekly hours?
- My values for the target factors, and which are required.
- Trackers tried before, and why they didn't work.
- Food mix (home, hawker, restaurant, packaged).
- When is a meal "the same", and should reuse need my confirmation?
- **To verify:** current Vercel Hobby terms and limits; a storage option; free AI tier availability, image support, quotas and data terms; the target formula and macro rules; coverage and usage rights of Malaysian food data.

## §3 Requirements
All MVP. **[CONFIRM]** marks a proposed value or rule, not a decision. "Values" means kcal, protein, carbs and fat.

**Deferred (owner, 2026-11-26):** FR-001, the unauthenticated criteria marked (U) and TH-02's sign-in controls are not built. Until they are, the app runs locally with fake data only. They still apply before deployment or real data.

| ID | Requirement |
|---|---|
| FR-001 | Only the owner can sign in and out; no public sign-up. Without an owner session, no data is read or changed and no AI call is made. Sign-in is the current 6-digit code from the owner's authenticator app (Google Authenticator). A 24-hour period starts at the first wrong code; after 10 wrong codes in it, new sign-ins are blocked until it ends or the owner unlocks them. |
| FR-002 | Code calculates separate gym and rest targets (values) from the §1 factors without AI; inputs are shown. Required: weight, height, age, sex, daily activity, training frequency, duration and intensity, fat-loss rate; body fat optional. Formula and macro rules: [TARGETS.md](TARGETS.md) (approved 2026-11-26). |
| FR-003 | The owner can override any target and return to the calculated value. A target change applies from today; past days keep theirs. |
| FR-004 | A daily gym/rest toggle selects the target set; untouched days are rest. Past days can be toggled. |
| FR-005 | The owner can manually create, view and edit entries of ≥1 item, each with name, portion (quantity, unit; grams allowed) and values ≥0. Units are free text, not converted. An entry has at most 20 items. Removing the last item is blocked, offering to remove the entry. Edits replace old values. |
| FR-006 | Removing an entry asks for confirmation. It hides the entry from views and totals but retains it, and it is exported. The app cannot restore it (owner, 2026-11-28). |
| FR-007 | Code computes all entry and day totals from item values; model-supplied totals are ignored. |
| FR-008 | Today shows day type, entries, and total, target and remainder (or excess) for each value. |
| FR-009 | A text description produces editable items with portions and values; nothing is saved until confirmed [CONFIRM]. |
| FR-010 | A meal photo does the same as FR-009. |
| FR-011 | The owner can edit, add or remove draft items, and edit saved ones, with zero AI calls. Changing only a saved item's quantity scales its calories and macros from the values loaded when editing began; typing one of those values stops this for the item (owner, 2026-11-28). An item with a different unit is not scaled. Items being typed in are not scaled; AI drafts are decided with T-08. |
| FR-012 | Model output with bad structure, no items, or missing, non-numeric or negative values is rejected. An item whose kcal differs >25% from 4P+4C+9F is flagged for review [CONFIRM]. |
| FR-013 | On AI error, timeout (30 s [CONFIRM]) or rejected output, manual entry opens with typed text kept. No automatic retry [CONFIRM]. |
| FR-014 | A daily cap counts every outbound AI call, including failures. At the cap, no call is made; a message gives the reset time and offers manual and saved entry. Cap value and midnight Malaysia-time reset [CONFIRM]. |
| FR-015 | The owner can save a meal for reuse (explicit save, not automatic [CONFIRM]). A saved food picked from the list, or whose name equals the text ignoring case and extra spaces, is offered with zero AI calls and added after confirmation [CONFIRM]. No fuzzy or photo matching [CONFIRM]. Duplicate names under the same matching rule are rejected. |
| FR-016 | Editing an entry or saved food never changes the other [CONFIRM]. |
| FR-017 | The owner can open a past date and see its entries, day type, totals and applicable targets. Adding or editing past entries is allowed [CONFIRM]. Dates before the first target show no target. |
| FR-018 | The owner can add and correct one bodyweight (kg, above 0 and at most 500) per date, past or today; saving a date again replaces it and there is no delete. The 7-day trend is the mean of readings in the 7 calendar days ending on each date; missing days are ignored (owner, 2026-11-28). |
| FR-019 | The owner can download all food entries (including hidden), saved foods, target inputs and history, day types and weights, as one unencrypted JSON file that the app cannot import (owner, 2026-11-28). |
| FR-020 | The app is installable on Android and iPhone. With no connection, an open app says it is offline and never reports an unsaved change as saved. Offline launch and data viewing are not supported. |
| FR-021 | Game progress (owner, 2026-11-28), worked out from stored records on each read; nothing new is stored. **Logged day:** at least one meal not removed. **XP:** 20 per logged day (today counts at once) and 10 per value on target on a logged day that has ended; extra meals add none. **On target** (bounds included, of that day's target for its day type): kcal 90–110%, protein 90–130%, carbs and fat 80–120%; none without a target or for a target of 0. **Level:** 1, plus 1 per 200 XP. **Streak:** logged days in a row; an unfinished today does not break it. **Badges:** first logged day; streaks of 3, 7 and 30 days; first protein day on target; first day with all four on target; 10 such days. Removing or editing meals, or changing a day type or today's targets, can change progress, badges included. A new badge or level is announced only if won since the app was opened. |
| FR-022 | The owner can give a saved meal 1 to 5 stars, or clear them (owner, 2026-11-28). Editing the meal keeps its rating. Ratings change no total and earn no XP. They are exported. |
| FR-023 | The owner can copy an earlier meal's items into the new-meal draft, from a meal on Today or History or from up to 4 different meals of the last 3 days shown on Add (owner, 2026-11-28). Nothing is saved until Save. A draft with typing in it is replaced only after the owner agrees, and never while its save is running or unconfirmed. The copy is not scaled by quantity (FR-011). |
| FR-024 | History has a month view, opened by a button (owner, 2026-11-29). Weeks start on Monday. It marks days with at least one meal not removed, and gym days; it does not judge targets. Choosing a day up to today opens it; future days and months cannot be chosen. It only reads: nothing new is stored. |

| ID | Non-functional requirement and test |
|---|---|
| NFR-001 | Photo selected → draft shown: p90 ≤15 s over 20 successful tries on Malaysian mobile data [CONFIRM]. |
| NFR-002 | Text submitted → draft shown: p90 ≤8 s under the same test [CONFIRM]. |
| NFR-003 | Recurring AI + hosting cost is RM0 per month, checked on provider billing pages [CONFIRM hard limit]. |
| NFR-004 | AI requests contain only meal text or photo and fixed instructions; the app adds no name, email, weight, height or history. Photo location metadata is stripped. Check captured requests. |
| NFR-005 | The app keeps no photo in storage or logs after success, failure or cancel [CONFIRM for last two]. Provider retention is outside this test. |
| NFR-006 | No automatic expiry or permanent deletion of food records (edits may replace values; no version history). Export record counts and values match stored data. |
| NFR-007 | A saved change appears on the other phone after reload. |
| NFR-008 | Core flows pass on the owner's Android and iPhone, installed; OS and browser versions [CONFIRM]. |

## §4 Stories and acceptance criteria
G/W/T = Given/When/Then. (−) = negative; (U) = unauthenticated. "Denied" = no data returned or changed, and no AI call.

**US-001 Access** (FR-001): As owner, I want private access so only I use my data.
- AC-001: G the owner account, W I sign in validly, T my data opens; after sign-out it is denied.
- AC-002 (−): G a wrong, expired or already used code, or blocked sign-in, W sign-in is tried, T no session is created.
- AC-003 (U): G no session, W a protected page or data request is opened, T denied.

**US-002 Targets and day type** (FR-002–004): As owner, I want gym and rest targets so I can compare intake.
- AC-004: G valid inputs, W calculated, T both sets match the approved formula's test examples with zero AI calls.
- AC-005: G an untouched day, W viewed, T rest targets apply; W toggled to gym, T gym targets apply and persist.
- AC-006: G an override, W saved then reset, T it applies, then the calculated value returns; earlier days do not change.
- AC-007 (−): G a missing required factor or nonpositive weight or height, W saved, T field errors show and nothing changes.
- AC-008 (U): G no session, W targets or day type are read or changed, T denied.

**US-003 Log and correct** (FR-005–007, FR-011): As owner, I want to log and correct meals so my record is useful.
- AC-009: G two valid items, W saved, T the entry total is their code-calculated sum.
- AC-010: G a draft or saved entry, W an item is added, edited or removed, T totals recalculate with zero AI calls; quantity-only changes to a saved item scale its values (FR-011).
- AC-011: G a saved entry, W removed, T it leaves views and totals but appears in stored records.
- AC-012 (−): G a blank name, nonpositive quantity or negative value, W saved, T it is rejected and stored data is unchanged.
- AC-013 (U): G no session, W entries are read, created, edited or removed, T denied.

**US-004 Today** (FR-007–008): As owner, I want today's totals against targets so I know what remains.
- AC-014: G known entries and targets, W Today opens, T code-calculated totals and remainder or excess match.
- AC-015 (−): G loading fails, W Today opens, T an error shows, not zero or stale totals presented as current.
- AC-016 (U): G no session, W Today is requested, T denied.

**US-005 AI estimate** (FR-009–014): As owner, I want an estimate from text or photo so logging is quicker.
- AC-017: G calls remain and no text match, W I submit text or a photo, T an editable draft appears and no entry exists until I confirm.
- AC-018 (−): G AI times out or errors, W estimating, T manual entry opens, typed text is kept, and nothing is saved.
- AC-019 (−): G output fails FR-012 rejection rules, W received, T it is not saved and manual entry opens.
- AC-020 (−): G the calorie/macro mismatch, W the draft shows, T that item is flagged.
- AC-021 (−): G the daily cap is reached, W text or a photo is submitted, T the FR-014 message shows and zero calls are made.
- AC-022: G model totals that disagree with items, W the draft shows, T totals are the code-calculated item sums.
- AC-023 (U): G no session, W an estimate is requested, T denied.

**US-006 Saved foods** (FR-015–016): As owner, I want to reuse meals so I avoid re-estimating.
- AC-024: G a saved food, W picked or its normalised name is typed, even at the cap, T it is offered with zero AI calls and logs once confirmed.
- AC-025: G a logged saved food, W either copy is edited, T the other is unchanged and no AI call occurs.
- AC-026 (−): G text that is only similar to a saved name, W submitted, T nothing is substituted or logged automatically.
- AC-027 (U): G no session, W saved foods are read, matched or changed, T denied.

**US-007 History** (FR-004, FR-017, FR-024): As owner, I want past days so I can review and correct them.
- AC-028: G data on a past date, W opened, T its entries, day type, totals and applicable targets show; an allowed correction updates only that date.
- AC-029 (−): G a future date, W selected as history, T it is refused and nothing is created.
- AC-030 (U): G no session, W history is read or changed, T denied.
- AC-043: G meals, a removed meal and a gym day in a month, W the month view opens, T only days with a meal not removed are marked as logged, gym days are marked, and choosing a day opens it.
- AC-044 (−): G a future or badly formed month, or a month that fails to load, W requested, T it is refused or an error with Retry shows; no day is presented as having no meals, and the chosen day stays usable.

**US-008 Weight** (FR-018): As owner, I want a weight trend so I can review my targets.
- AC-031: G readings with gaps, W trend shows, T each point matches the FR-018 mean.
- AC-032 (−): G a nonpositive weight or future date, W saved, T it is rejected.
- AC-033 (U): G no session, W weights are read or changed, T denied.

**US-009 Export** (FR-006, FR-019): As owner, I want a copy of my records so I don't depend on one store.
- AC-034: G records including a hidden entry, W exported, T every FR-019 record is present with matching values.
- AC-035 (−): G export fails partway, W it ends, T an error shows and no partial file is presented as complete.
- AC-036 (U): G no session, W export is requested, T denied.

**US-010 Install** (FR-020): As owner, I want it on my home screen so I can open it quickly.
- AC-037: G either phone online, W installed and launched, T it opens as a standalone app.
- AC-038 (−): G the open app loses connection, W I save, T it shows offline or failed, never saved, and queues nothing.
- AC-039 (U): G no session, W the installed app launches online, T only sign-in shows.
**US-011 Game progress** (FR-021): As owner, I want a streak, levels and badges so logging is more rewarding.
- AC-040: G known meals, targets and day types, W progress is read, T XP, level, streak and badges match FR-021, including both bounds of each range.
- AC-041 (−): G values below or above a range, or an unfinished today, W progress is read, T no on-target XP is given for them.
- AC-042 (−): G progress fails to load, W Today opens, T the day, targets and meals still show, with a way to load progress again.

## §5 Roles
| Role | Access |
|---|---|
| Owner (one) | All app functions and own data; no permanent food deletion in the app |
| Anonymous or any other identity | Sign-in screen and non-personal install files only |

No admin or second-user role. The AI provider is an external service, not a user: it receives NFR-004 data, and its output is untrusted. Hosting and storage console access is outside app roles; protecting it is [CONFIRM].

## §6 Scope (accepted)
Acceptance covers each item's bucket; rules marked [CONFIRM] elsewhere remain open.

| Candidate | Scope | Reason |
|---|---|---|
| Auth | MVP | Health-adjacent data is online. |
| Set targets | MVP | Needed for comparison; includes day toggle. |
| Manual log | MVP | Works without AI and is its fallback. |
| AI text estimate | MVP | Matches my current habit. |
| AI photo estimate | MVP | In the brief; depends on a suitable free tier. |
| Edit result | MVP | Estimates need correction. |
| Saved foods | MVP | Reuse is confirmed. |
| Today dashboard | MVP | Answers the core problem. |
| Day history | MVP | Makes retained records usable. |
| History month view | MVP (added 2026-11-29) | Owner request: find past days with records. |
| Weight log + 7-day trend | MVP | Supports target review, though the brief calls the trend optional. |
| Data export | MVP | Provides an owner-held copy; restore/import is not included. |
| PWA install | MVP | Installability is confirmed. |
| Offline view | Out of scope | I chose online only; only an offline notice is included. |
| Barcode scan | Later | Not requested; packaged-food share is unknown. |
| Meal rating | MVP (added 2026-11-28) | Owner request. |
| Repeat an earlier meal | MVP (added 2026-11-28) | Owner request: faster logging without saved foods. |
| Game progress: streak, XP, levels, badges | MVP (added 2026-11-28) | Owner request. Calculated only. Risk: scores can make eating stressful; eating below a range earns nothing for that value. |
| Weekly summary | Later | Daily views and trend come first. |
| Offline logging queue | Out of scope | Conflicts with online only. |
| Multi-user | Out of scope | Single-user product. |
| Meal planning / AI coaching | Out of scope | Beyond logging and comparison. |

## §7 Architecture (APPROVED WITH CHECKS)
Approved 2026-11-25, subject to the terms checks (Vercel and AI provider, including whether this use qualifies) before real data is stored or sent to AI, and the T-01 technical checks. A failed check reopens that choice. Numeric settings, added bounds and unresolved questions are not yet confirmed.

**Owner decisions on the terms (2026-11-25):** (1) Vercel: opt out of model training. The terms say this is possible in Team account settings; completion is not yet confirmed, and exact steps are unverified. The opt-out does not remove Vercel's other rights to content or system data. (2) AI provider: I judge that this app qualifies for use despite the "not for consumer use" term. The provider has not confirmed this. (That judgement was about Groq; on 2026-12-06 the owner chose Gemini Free instead, see AI provider below, and the judgement has not been made again for Google's terms.) T-01 technical checks still apply.

Provider facts come from official pages read through a research helper on 2026-11-25; recheck in T-01. All numeric settings are [CONFIRM].

**Shape:** one repository, one Vercel project, one origin: a static PWA at `/` and one FastAPI app at `/api/v1` (single-project routing: verify in T-01). Postgres holds the data; only the backend calls AI. Modules: `auth`, `targets`, `entries` (includes history and totals), `estimates` (AI, photo, cap), `saved_foods`, `weight`, `export`. Modules call each other's service functions; only `estimates` knows the provider. No queue, cache, object storage or extra service.

```
Phone PWA ──HTTPS, same origin──> FastAPI ──> Supabase Postgres
                                     └──────> AI provider (through adapter)
```

**Data rules:** drafts are not stored server-side; removal sets `deleted_at`; targets are effective-dated; entries copy values from saved foods; instants are UTC and each record's day is its `Asia/Kuala_Lumpur` date.

### Choices
**Frontend**
- Recommend: keep React + Vite + TypeScript + vite-plugin-pwa + Tailwind. You know React; no server rendering is needed.
- Alternative: the same without vite-plugin-pwa, using a hand-written manifest and offline handling.
- Main risk: a service worker serves an old build or caches private data. Precache static files only, never `/api`; prompt to update.

**Backend**
- Recommend: keep FastAPI + Pydantic + SQLAlchemy 2 + Alembic. Pydantic checks requests and AI output. Use sync sessions; migrate as a release step.
- Alternative: Laravel, which you know; its fit with Vercel is unverified.
- Main risk: function and database cold starts miss NFR-001/002. Measure in T-01.

**Database**
- Chosen (owner, 2026-11-26, replaces Neon): Supabase Free Postgres, Singapore, used only as Postgres, with the Data API off. The app uses the transaction pooler. Details in [ADR-0002](adr/0002-database-hosting.md).
- Alternative: SQLite on an always-on host with a persistent disk; simpler, but unsuited to Vercel functions.
- Main risk: Free has no backups to download, and a project with low activity over 7 days may be paused.

**Backup and restore** (SQLite would need a safe file snapshot instead of a dump)
- Recommend: weekly encrypted `pg_dump` to your computer, also before migrations; restore into an empty database before real use, then quarterly. App export is the readable copy.
- Alternative: schedule that dump on your computer.
- Main risk: you lose changes since the last dump; a skipped dump widens the gap.

**Auth** (Google Authenticator codes chosen 2026-11-26, replacing Google sign-in. **The code was removed the same day and sign-in is deferred**, so most of this is not what runs now: only the `Origin` check on writes and `no-store` remain)
- Chosen: time-based one-time codes (TOTP, RFC 6238; SHA-1, 6 digits, 30 s, one step either side) built on the standard library. The shared key is the server setting `TOTP_SECRET`, not a database value. An HttpOnly, Secure, SameSite=Lax cookie (30 days) references a revocable database session.
- Alternatives: Google OpenID Connect (built first, then removed by owner decision); a password as well as the code (not chosen).
- Main risk: the code is the only factor and has 6 digits. With at most 10 wrong codes in each such period, the estimated chance of a successful guess is about 1% per year of nonstop trying. The same limit lets a stranger block new sign-ins; `unlock` clears it. Anyone who gets the key can sign in.
- As built (T-02): `POST /api/v1/auth/login` needs the app's `Origin` and reads at most 256 bytes. The owner row is locked during each attempt, so parallel requests get no extra guesses and a code works once. Blocked attempts are refused without checking the code. A success does not reset the count; malformed requests don't count.
- Recovery: new key, then revoke all sessions.
- Cookie consequence: same origin, so no CORS allowance; cookies need CSRF defence (exact `Origin` check on writes; GET changes nothing). A bearer token avoids that CSRF risk but is script-readable in browser storage.

**Hosting + HTTPS** (all options also depend on AI quota)

| Option | Fit | Main catch |
|---|---|---|
| **A. Vercel Hobby + Supabase (chosen)** | Your plan; HTTPS; personal/non-commercial use; 4.5 MB request limit | Terms say Vercel may use Hobby "Your Content" to train AI; scope and opt-out unchecked |
| B. Render Free + Neon (alternative) | Runs a web service | Sleeps after 15 minutes, about 1 minute to wake (its own free database expires after 30 days) |
| C. Own always-on machine + HTTPS tunnel | Can use SQLite | Power, patching and backups are yours; tunnel and domain cost unverified |

Main risk of A: those content terms may conflict with limiting third-party use. Read them before storing real data.

**AI provider**
- **Chosen (owner, 2026-12-06, replaces Groq as the recommendation): Gemini API free tier**, Google AI Studio, no payment method. Malaysia is on Google's available-regions list; the page does not mention the free tier, so check at signup. **Model (owner, 2026-12-06): `gemini-3.5-flash-lite`**: free, image input, Stable (page updated July 2026), no access restriction shown. Google's 2.5 page recommends it for new projects. Thinking is supported; set the level explicitly, and note that thinking tokens count against the output cap, so set the cap above the 1,024 below or the JSON may be cut off (default level and image limits are not shown on its page: check in T-01). **Fallback: `gemini-2.5-flash-lite`**: free, image input, thinking off by default, but Google limits access to it to past users, so a new key may be refused. Avoid `gemini-3.1-flash-lite` (shuts down 2027-05-07) and preview models. Structured output takes a JSON schema (`minLength` and `maxLength` are ignored, and large nested schemas can fail), so Pydantic bounds stay the real check. Image plus schema together is unverified.
- **Terms the owner accepts with this choice:** free-tier input is used to improve Google's products and may be read by human reviewers, and Google says not to submit sensitive data. No retention period is stated for unpaid use. Because of this, **only fake or non-sensitive meals and photos may be sent**, and photos must contain no faces, documents or screens. Owner to confirm that the business-use wording in the terms does not block a personal app (unresolved, as it was for Groq). Free quotas are "not guaranteed"; read the real limits in AI Studio.
- Fallbacks, same adapter (`AI_PROVIDER`): Cloudflare Workers AI (free 10,000 Neurons a day; it says it does not train on customer content and keeps inputs only until the response; only `kimi-k2.6` is described with both vision and structured outputs; Malaysia: no restriction found) and Groq Free (no training or default retention; `qwen/qwen3.8-27b` is Preview and its free quota is unverified). Gemini paid tier would end the training and review terms but is not RM0 (US$5 minimum purchase shown).
- Main risk: the training and human-review terms make this the weakest option for privacy; it fits only while data is fake, and **moving to real meals needs a provider change or the paid tier first**. Also: image + schema, quota and Malaysian-food quality are unverified.

**AI integration**
- Recommend: `EstimateProvider.estimate(text | image) → raw output + usage`; one real adapter and a fake for tests (success, bad output, timeout, error). Production refuses the fake.
- Alternative: call the provider SDK from the service; less code, harder to test or switch.
- Main risk: providers differ in schema, token and timeout behaviour, so switching needs retesting.

| Setting | Proposal |
|---|---|
| Config | `AI_PROVIDER`, `AI_MODEL`, `AI_PROVIDER_KEY`, `AI_DAILY_CALL_LIMIT` and other limits from server environment |
| Output | Strict schema, then Pydantic validation: items with name, quantity, unit, values. No totals; extra fields are dropped (AC-022). No tools |
| Bounds (add to FR-012) | Reject non-finite numbers; >20 items; name >100 characters; per item: quantity >5000, kcal >5000, any macro >500 g |
| Limits | 1024 output tokens (Gemini counts thinking tokens against the cap, so set it higher or the JSON may be cut off; check in T-01); 30 s total timeout; function limit 60 s |
| Retry | None; disable SDK retries. A user retry is a new call |
| Cap | 20 attempts per Malaysia day; reserve atomically in Postgres before calling; never refund; 0 disables AI; database failure means no call |
| Usage log | Database row: time, provider, model, input type, status, latency, tokens if returned, error code; no meal text, photo or raw output |

**Photo pipeline**
- Recommend: phone re-encodes to JPEG (longest edge 1600 px, ≤2 MB) → raw `image/jpeg` body → check session before reading → stream with 3 MB cap → check signature, decode, one frame, ≤4 megapixels → re-encode without metadata → AI → release memory. Never write or log it.
- Alternative: multipart upload; conventional, but may spool to temporary disk (NFR-005).
- Main risk: downscaling hurts estimates, or an iPhone image format fails. Test both phones.

**Errors**
- Recommend: `application/problem+json` (RFC 9457) with `status`, `title`, `code`, `errors`, `request_id`; no stack traces or provider bodies.
- Alternative: FastAPI's default errors; less work, inconsistent shapes.
- Main risk: unhandled errors bypass the format; test them.

**API versioning**
- Recommend: `/api/v1`; compatible changes stay in v1. Alternative: no version prefix.
- Main risk: a cached old frontend meets a changed API; prompt to update.

**IDs**
- Recommend: server-generated UUIDv4; an ID never grants access. **Exceptions (owner):** the browser makes a meal's UUIDv4 (2026-11-27), and that of each item added in an edit (2026-11-28), so that a save sent twice stores nothing twice. Alternative: integer sequences, smaller and ordered.
- Main risk: UUIDv4 gives no order; sort by timestamps.

## §8 Threat model (APPROVED WITH CHECKS)
Same conditions as §7. Tests are planned, not run.

**Current state (2026-11-26):** sign-in is deferred, so TH-02 is **not mitigated**: anyone who can reach the app can use it. For now it must run only with fake data, locally or in the private Vercel deployment where Vercel Authentication covers every address (owner, 2026-11-28; see TASKS.md); writes from other websites are refused by the `Origin` check.

No template was supplied; these five questions are my proposal [CONFIRM].

**1. What are we protecting?** Health-adjacent data (§1), photos in transit, sessions, secrets (AI key, database, session, sign-in key), AI quota and record survival.

**2. Who or what can harm it?** Internet strangers, someone with a stolen session or phone, crafted files or photo text, wrong model output, our bugs and mistakes, and provider loss.

**3. Where are the boundaries?** Phone → API; API → database; API → AI; the authenticator app and any backup of its key; hosting, database and repository accounts.

**4. What do we do, and how do we verify it?** Automated tests use the fake provider.

| Threat | Design decision | Verifying test |
|---|---|---|
| TH-01 AI key exposure | Key only in production server environment; no `VITE_` secrets; redacted logs; secret scan; previews and CI have no real key | CI scans repository and built files with a canary secret in place; force a provider error and find no canary in response or logs |
| TH-02 Unauthenticated data access | Deny by default; only sign-in routes are public; one-time codes with a limit on wrong guesses; revocable sessions; CSRF check; `no-store` on API responses; previews never use production data | For every route, anonymous, expired and revoked requests are denied with no change or AI call; wrong, reused and blocked codes start no session, also in parallel; writes with wrong or missing Origin fail; no private data cached after sign-out |
| TH-03 Upload abuse | Photo pipeline limits, enforced before any AI call | Oversize (false or absent length), non-JPEG, spoofed type, corrupt file and pixel bomb are rejected with zero AI calls; a valid photo leaves no stored file or logged bytes, and the AI request has no EXIF |
| TH-04 Runaway cost (loop or stolen session) | Atomic cap, no retries, token and time limits; no payment method at provider; operator command revokes all sessions; cap 0 stops AI | 50 concurrent requests with cap 20 make exactly 20 fake calls; failures count; a timeout makes one call; cap 0 and revoked sessions make none; check billing setup by hand |
| TH-05 Prompt injection in photo text | Output is untrusted; no tools, secrets or history in the request; schema and bounds; render as text; owner confirms | Fake returns injected instructions, extra fields and HTML: no action or script runs, extras are dropped, nothing saves before confirm. Real-model injection photo is a manual smoke test |
| TH-06 Bad numbers | Reject invalid or out-of-bounds values; flag calorie/macro mismatch; code computes totals; owner reviews | Table tests: negative, NaN, infinity, strings, huge and boundary values; mismatch is flagged; false model total is ignored |
| TH-07 Data loss | Soft delete; export; independent encrypted dumps, several kept; recovery key stored apart; try destructive migrations on a copy | Restore a dump into an empty database and match counts and totals; export matches stored data; removed entries survive both |

**5. What risk remains?** Plausible but wrong estimates, including from injected text; a stolen live session can read and change data until revoked (the cap protects only AI quota); a guessed sign-in code (limited, not impossible); a leaked sign-in key; new sign-ins blocked by a stranger; compromised owner or provider accounts (use MFA); providers' handling of submitted data; loss since the last dump.

## Unresolved questions
Since answered: sign-in (question 3; Google Authenticator codes, 2026-11-26). Since 2026-11-25: the last 8 backups are kept; the schema in [DATA-MODEL.md](DATA-MODEL.md) is approved.

1. **Third-party terms:** do you accept Vercel's Hobby content-training term (after checking scope and opt-out) and Gemini's free-tier training, human-review and business-use terms? Who confirms that your use qualifies? If not, what replaces A or Gemini Free?
2. **Money:** if no free AI option qualifies or works, will you pay (breaking RM0), or ship manual logging first and drop AI from MVP?
3. **Sign-in:** answered: Google Authenticator codes.
4. **Backups:** can you run a weekly dump, and is losing up to a week acceptable?
5. **Limits:** do you accept 20 AI calls a day, the added output bounds, 30-day sessions and my five threat-model questions (or do you have a template)?

T-01 must also verify: routing both apps in one Vercel project, Vercel's temporary filesystem, Gemini free quota and image + schema (and the same for the fallbacks if needed), estimate quality on local dishes, and cold-start times.

## §10 Screens (PROPOSED)
**Update (owner, 2026-11-28):** the screens now follow a Figma Make design (brief in [FIGMA-PROMPT.md](FIGMA-PROMPT.md)): navy `#1D1A4A`, lavender `#B8B3FF`, white, thick outlines and solid offset shadows, with Nunito served by the app (`@fontsource/nunito`, OFL-1.1). [tokens.css](../frontend/src/tokens.css) is the source of truth and **replaces the colour table below**. The design's AI and saved-food screens wait for their tasks.

**Update 2 (owner, 2026-11-28): this replaces the Components, Effect moments, Effects setting, Effect budget and vendoring text below.** All eleven Sakuga VFX controls are in use, vendored unchanged in [frontend/public/sakuga](../frontend/public/sakuga) (MIT, commit `c3dabb1`); results of checks are under S-01 in [TASKS.md](TASKS.md). Settings has one "Anime animations" switch per device, on by default; off, or if a file fails to load, native controls are used. A Sakuga loading bar shows when the app first opens in a browser session (about 2 s, skipped for reduced motion) and while an export is prepared; a thin bar shows during every request. Success messages use the Sakuga toast; failures stay on screen beside what failed. **Navigation:** Today, History, Add, Weight, Settings; Progress opens from the streak on Today. Settings has three tabs: Targets, My data, App. History views past days and edits or removes their meals; adding to a past day is not built.
This PRD has no §9; the approved data model is in [DATA-MODEL.md](DATA-MODEL.md). New values are [CONFIRM].

**Style reference** (`c3dabb1`; read README, SKILL.md and listings only):
- Eleven listed controls (the README table says "twelve" but lists 11): plain at rest; springs and drawn effects on use.
- One file per control, each with a ~40 KB core copy; the first loaded shares one canvas and loop. Toggle is ~500 KB.
- Plain scripts, `--sk-*` colours, attributes/properties and events; value controls are form-associated.
- Reduced motion removes effects; springs and state changes remain.
- Canvas ignores pointers, sits at the highest z-index; some effects sit inside a control and can clip.
- Tested only in headless Chromium: not Safari, Firefox, real phones or screen readers.
- No effects-level setting, hidden-tab pause or effect limit is documented. README says MIT.

### Screens
Phone-first, one column. Bottom navigation: Today, Saved, History, Weight, Settings; Add is Today's main action. Signed out shows only the code sign-in form (US-001).

**Shared states:** loading = static skeleton, never zeros or stale "current" data (AC-015); load error = message + Retry; save error = keep input, "Not saved"; validation = field text + icon, focus first error; offline = banner, keep form in memory, disable save/AI, no queue (US-010); expired or refused session = hide private data, show sign-in. A failed save is never retried automatically. A meal save or removal that is running or unconfirmed keeps its form: other screens show a notice with a link back once it fails, until a retry succeeds or the owner discards it (owner, 2026-11-28). Edits never sent are discarded on leaving the edit screen; the new-meal draft is kept; a reload loses everything unsaved.

| Screen; stories | Purpose; layout priority | Empty and specific states |
|---|---|---|
| Today; US-002–004 | Compare today. Day toggle → Add → four macro bars → meals | "No meals yet" + Add; no targets → link to Settings; failed toggle reverts with text |
| Add meal; US-003, 005, 006 | Log. Method tabs, **Saved first** → input → action; manual entry linked in every tab | No saved foods → Text/manual; exact match offers saved food; invalid text, type or size; analysing: static status + Cancel (call still counts); failed/timeout/rejected → manual, typed text kept; cap → reset time, Saved/manual. Camera denied → choose a file or Text (the app may not detect OS denial) |
| Review & edit; US-003, 005, 006 | Confirm or correct. Totals → flagged items → items → portion multiplier → Save; "Save as reusable meal" secondary | Also manual entry and entry editing. "Not saved yet"; low-confidence = FR-012 mismatch only ("Check values", no score); invalid fields; last item blocked, offer remove meal; duplicate saved name |
| Saved foods; US-006 | Reuse/edit. Name-ordered list → pick; edit secondary | "Save a meal from review"; duplicate name, invalid item, last item blocked; no delete |
| Day history; US-007 (US-002, 003) | Review past. Date → day type → totals/targets → meals; add/edit | No meals; "No target" before first target; future date refused |
| Weight/trend; US-008 | Log and review. Entry (kg, date) → 7-day trend chart → readings as text | No readings; gaps; invalid weight/future date; same date edits the reading |
| Settings; US-001, 002, 009, 010 | Targets (inputs, calculated, override/reset) → effects → export → install help → sign out | No targets; required-field errors; export preparing/failed (no partial success, AC-035); formula still unapproved |

**Repeat meal (under ~15 s):** Today → Add → pick saved → Save. Three taps from Today; multiplier defaults to 1×; no AI call or required effect. Test: warm app, signed in, median of 5 runs ≤15 s; measure cold start separately.

**Multiplier:** scales every draft item's quantity and values from the opening values (not each step), 0.25–3×, step 0.25, with −/+ buttons and quantity fields for other amounts. It doesn't change the saved food.

### Components
| Need | Choice | Effect moment |
|---|---|---|
| Save meal | `sakuga-button` for this action only | After server success |
| Gym/rest | `sakuga-toggle`, with "Gym"/"Rest" text | After the change is saved; effects load only if enabled |
| Add method | **Change:** own accessible tabs; no `sakuga-tabs` (every switch fires) | None |
| Multiplier | **Change:** native range + buttons; no `sakuga-slider` (fires while dragging) | None |
| Macro progress | **Change:** native bars + numbers; no `sakuga-progress` (animates as values are set) | One separate reaction when a target is reached |
| Description | Native textarea; no `sakuga-input` (every key) | None |
| Settings | Native radio (effects, sex), selects and fields; no `sakuga-checkbox`/`sakuga-radio` | None |
| Saved/error message | App toast + persistent inline error; no `sakuga-toast` (also animates errors) | None; "Meal saved" is text + icon |
| Tooltip / rating | Visible help text; **neither used** | None |

Other UI is native: navigation, lists, date and file inputs, dialog, banner, skeleton, trend chart.

**Effect moments:** (1) meal saved; (2) protein reaches its target for the first time that day on this device, after a save [CONFIRM: not calories]; (3) day type changed. If 1 and 2 coincide, show only 2. Never on load, list rows, tabs, errors or past-day edits. The button's built-in effects fire on press, so success-only firing needs a spike; if it can't be done cleanly, use a native Save button.

**Effects setting:** Off / **Low (default)** / Full, kept on each device; no schema change. Off: native controls and no effect scripts. Low: one small reaction, no lettering. Full: library reaction at the same moments. Reduced motion forces Off for effects; the app also stops its own movement. Low is **not documented as supported**; until it is proven, ship effects Off [CONFIRM]. The setting itself needs a new §3 requirement.

### Tokens
One file, `tokens.css`, is the source of truth; `--sk-*` are aliases only. Ratios below are on white / `#F5F3FA`, calculated for these proposed colours.

| App token | Value (ratios) | Use; alias |
|---|---|---|
| `--rc-surface`, `--rc-surface-alt` | `#FFFFFF`, `#F5F3FA` | Backgrounds; `--sk-card` ← surface |
| `--rc-text` | `#1F1A2E` (16.86 / 15.32) | Text; `--sk-ink` |
| `--rc-text-muted` | `#575068` (7.63 / 6.93) | Secondary text |
| `--rc-border` | `#6B6382` (5.63 / 5.11) | Control borders |
| `--rc-primary` | `#4B35A8` (8.85 / 8.04); white on it 8.85 | Actions; `--sk-pri` |
| `--rc-accent-text` | `#9D174D` (7.88 / 7.17) | Meaningful accent; `--sk-acc` |
| `--rc-success`, `--rc-warning`, `--rc-danger` | `#166534` (7.13 / 6.48), `#854D0E` (6.85 / 6.23), `#B42318` (6.57 / 5.97) | State with text + icon |
| `--rc-focus` | `#1D4ED8` (6.70 / 6.09) | Focus ring |
| `--rc-decor-lavender`, `--rc-decor-pink` | `#D9D2F7`, `#F9A8D4` | Decoration only; never text or required state |
| `--rc-fx-shadow` | `#D9D2F7` | `--sk-sh` |

The full `--sk-*` list, component defaults and the effects palette are unread; audit every pair in the rendered controls. CSS variables may not change canvas colours.

### Effect budget (targets, not library guarantees)
One shared overlay, `pointer-events: none`; at most **1 reaction at once**, extras dropped; ≤1.2 s; Low ≤12 drawn shapes, Full uses ≤1 word; canvas pixel ratio ≤2; **0 animation frames at rest** (within 200 ms after a reaction); hidden tab cancels and never replays; no frame task >50 ms on your Android phone, and check smoothness on both. Lazy-load button and toggle (about 580 KB raw from the listed sizes), never on first paint when Off.

### Accessibility (WCAG 2.2 AA target, not yet verified)
- 44×44 px targets (your rule; AA minimum is 24 px). The range has −/+ buttons (no drag required).
- Text 4.5:1; also hold required borders to 4.5:1; visible focus not hidden by navigation or toast.
- Bars show "Protein 132 / 120 g, 12 g over", "…left" or "On target"; icon + words, never colour alone.
- Effects canvas `aria-hidden`; results use text/icon and a live region. Toasts don't steal focus; errors stay.
- Labels, error links, correct tab/toggle semantics, keyboard use, 200% text, 320 px reflow.
- Chart has a text table. Test VoiceOver and TalkBack; shadow-DOM controls especially.

### PWA, vendoring and React
- Vendor only `button.js`, `toggle.js` and LICENSE into the repo, record the commit, and ship the MIT notice with the app. No CDN, hot-linking or `art/`. README says art needed by controls is embedded. **Review both files and their embedded core before vendoring:** they would run with access to health data; verify no network calls.
- Precache static shell and vendored files, never API data; Off still downloads them if precached, but doesn't execute them. Prompt before updating, so a draft isn't lost. Offline launch stays unsupported (any cached shell shows only the offline notice).
- §7 fixes no React version. **Pin React 19.x** [CONFIRM]. React 19 supports custom elements: matching instance properties are set as properties, otherwise attributes; custom events use `on` + exact name. [React docs](https://react.dev/reference/react-dom/components#custom-html-elements).
- Thin wrappers `<SaveButton>` and `<DayToggle>`: load the plain script once, await `customElements.whenDefined`, render a native fallback meanwhile or on failure, never swap during interaction; set state and call methods through typed refs; listen with `ref` + `addEventListener` (handles `sakuga:done` safely). Add JSX types in `declare module "react"` (module path depends on tsconfig). No SSR.
- **Friction:** load timing, state sync/reverting a toggle, events, hand-written types, shadow styling and iPhone form behaviour. No stack change proposed.

### Risks and open questions
**Risks:** Low and success-only effects may require editing vendored code; budget, hidden pause, canvas accessibility and zero idle loop are unverified; overlay may cover dialogs; clipped effects; Safari/screen readers untested; downloads and battery; updates may overwrite local changes; cold starts threaten 15 s.

**Open:**
1. Answered (2026-11-25): a later spike may read `button.js`/`toggle.js`, including their embedded core, and patch the vendored copies if needed (task S-01).
2. Until Low works, ship effects Off?
3. Is protein the right "target reached" moment?
4. Add the effects setting, multiplier and 15-second test to §3?
5. Confirm React 19.x and the proposed colours, multiplier range and budget.
