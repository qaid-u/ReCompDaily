# ReComp data model (APPROVED 2026-11-25)
PostgreSQL; Alembic migrations are the schema's source. Columns are **NOT NULL unless marked `?`**. `id` = `uuid` PK, default `gen_random_uuid()`, also the public ID; date-keyed tables use the date. One owner, so records have no `owner_id`.

**Types:** `M` = four columns `kcal, protein_g, carbs_g, fat_g`, `numeric(8,2)`, each `CHECK BETWEEN 0 AND 999999.99`. `ts` = `timestamptz`.

## Tables
| Table (why) | Columns and constraints |
|---|---|
| `owner` (FR-001) | `id`; `only_one boolean` unique, check true; `last_totp_step bigint?` (no code works twice); `failed_count int` ≥0, default 0, and `failed_window_started_at ts?` (limit on wrong codes) |
| `auth_session` (§7) | `id`; `owner_id`; `token_hash bytea unique`; `created_at ts`; `expires_at ts` > created; `revoked_at ts?`. Cookie holds a random token; DB holds its hash |
| `target_set` (FR-002–003) | `effective_from date` PK; `formula_version text`; `weight_kg, height_cm numeric(5,2)` >0; `other_inputs jsonb` object; calculated `gym_M?`, `rest_M?`; nullable `gym_override_M?`, `rest_override_M?`. Effective value = override, else calculated. Calculated values are all set, or all empty (no target could be calculated) with every override set (owner, 2026-11-26; migration `0005`) |
| `day_setting` (FR-004) | `local_date` PK; `day_type text` in (`gym`,`rest`). No row = rest |
| `meal` (FR-005–006, 017, 022) | `id`; `logged_at ts` (when it counts); `local_date date`; `created_at ts`; `deleted_at ts?`; `rating smallint?` 1–5 (migration `0007`) |
| `meal_item` (FR-005, 011) | `id`; `meal_id`; `position smallint` ≥0; `name varchar(100)` non-blank; `quantity numeric(8,2)` >0 and ≤999999.99; `unit varchar(20)` non-blank; `M`; `source text` in (`manual`,`ai`,`saved`); `deleted_at ts?` |
| `saved_food` (FR-015) | `id`; `name varchar(100)` non-blank; `name_key text unique` non-blank; `created_at ts`. A reusable meal |
| `saved_food_item` (FR-015–016) | `id`; `saved_food_id`; `position`, `name`, `quantity`, `unit`, `M`, `deleted_at?` as in `meal_item` |
| `weight_log` (FR-018) | `local_date` PK; `weight_kg numeric(5,2)` >0 and ≤500 |
| `ai_daily_counter` (FR-014, migration `0008`) | `local_date` PK; `attempts int` ≥0 |
| `ai_usage_log` (§7, migration `0008`) | `id`; `created_at ts`; `local_date`; `provider, model text`; `input_type` in (`text`,`photo`); `status` in (`reserved`,`ok`,`rejected`,`timeout`,`error`); `latency_ms int?`, `tokens_in int?`, `tokens_out int?` (all ≥0); `error_code text?` |

**Dropped:** timezone setting (fixed zone); `confidence` (no requirement); `grams` (replaced by quantity + unit; grams is a unit); stored totals; review flag (computed); photo fields; recent-use tracking; saved-food link on meals (values are copied).
**Added:** sessions, target history, day settings, saved-food items and the cap counter.

**Foreign keys:** `auth_session → owner`: CASCADE. `meal_item → meal` and `saved_food_item → saved_food`: RESTRICT. The app database role has **no DELETE** on target, day, food or weight tables; removal sets `deleted_at` (NFR-006). Migrations use a separate role.
**App rules:** an active meal or saved food has ≥1 active item; no future meal or weight date; removing a meal sets only its `deleted_at`; past `target_set` rows never change (same-day edits replace today's). Targets for a date = latest row on or before it.

## Gotchas
- **Repeated saves:** the browser makes `meal.id` (UUIDv4) before saving (owner, 2026-11-27). The same ID with the same items returns the stored entry; with other content, or for a removed entry, it is refused.
- **Edits (2026-11-28):** an edit sends every item the meal should have; the browser makes the ID (UUIDv4) of an added one (owner). Kept items are updated in place and keep their `source`; left-out items get `deleted_at`. The meal's time and day stay. The last edit wins, so one that lists an item removed meanwhile brings it back; it never brings back a removed meal. Changes to one meal take turns (row lock on `meal`).
- **Not set up yet:** the app database role without DELETE (see Foreign keys). No migration creates it; it is needed before real data.
- **Day boundary:** the server derives `local_date` from `logged_at` at midnight `Asia/Kuala_Lumpur`, also for backdated meals. `CHECK (local_date = (logged_at AT TIME ZONE 'Asia/Kuala_Lumpur')::date)` (test in migration). Travel doesn't change the zone. Weight and day settings are plain dates.
- **Precision:** use SQL `numeric` and Python `Decimal`, never float; round half-up to 2 places per item. The server sums saved values; display rounding comes last. Send decimals as JSON strings; draft sums in the browser use integer hundredths. The upper checks also reject `NaN`.
- **Numbers sent in (owner, 2026-11-28):** quantities, calorie and macro values and target overrides are accepted only as text made of the digits 0–9 with at most 2 decimal places (`150`, `0.5`), as the browser reads them. JSON numbers and forms such as `300.000`, `+300` or `3e2` get a field error. Target inputs (weight, height and the rest) are not covered.
- **Downgrades:** `0005`, `0006` and `0007` lock their tables before checking for data, so that a save in progress cannot be dropped with them. `0007` refuses while there is any weight or rating.
- **Scaling:** scale from the values loaded when editing began, not each keystroke. Repeated saves can still accumulate rounding.
- **Totals are derived**, never stored: `SUM` over active items in active meals. This avoids stale totals.
- **Cap:** only when cap > 0, one upsert increments the counter if `attempts < cap` and returns a row. In the same transaction insert the `reserved` log; commit before calling AI. No row means no call. Stuck reservations still count.

## Indexes (besides these, only primary keys)
| Index | Named query |
|---|---|
| `meal(local_date, logged_at) WHERE deleted_at IS NULL` | day entries and totals by `local_date` |
| `meal_item(meal_id, position)` | load a day's meal items |
| unique `saved_food(name_key)` | exact saved-name match; name-ordered list |
| `saved_food_item(saved_food_id, position)` | load a picked saved food |
| unique `auth_session(token_hash)` | authenticate a request |
| unique `owner(only_one)` | single-owner constraint |

Date-key PKs serve "weight series" (read from 6 days before the first point), "targets on date" and "day type on date". Export reads everything. The small AI log needs no extra index.

**Export format (version 3, 2026-12-06; 2 added weights and ratings, 3 saved foods):** one JSON object with `format` (`recomp-export`), `version`, `exported_at`, `time_zone`, `counts`, `meals` (each with its `items`), `target_sets`, `day_settings`, `weights` and `saved_foods` (each with its `items`). Rows carry every column under its own name, removed rows too. Decimals are strings; instants use the `+08:00` offset. Totals and effective targets are not included: effective = override, else calculated. All of it is read in one read-only, repeatable-read transaction. A new table must be added to the export or listed as left out; a test fails otherwise.

## Sensitive data and retention
- **Health-adjacent:** targets and inputs, day types, food, weights. **Secrets:** session hash (the sign-in key is a server setting, not in the database). No email or name field.
- **Protection:** owner-only API, TLS, parameterised queries, no values in logs, least-privilege database role, MFA on provider accounts, encrypted dumps. Verify provider encryption at rest; no column-level encryption proposed. Export omits owner, session and AI tables.
- **Retention:** targets, days, food (including removed) and weights: no expiry. Expired or revoked sessions may be purged. AI counter and log: keep for now. Dumps contain everything; keep the last 8.
- **Original photos: not stored**, in database, files or logs; AI provider retention is separate.

## Seed and migrations
Alembic: one reviewed initial migration, later one per change, run as a release step, never at app start. Test on an empty database and a copy with data; dump first. Fix forward in production; add before removing columns. No personal seed data: an operator command creates the owner. Development and CI use fake data. Target rules are in [TARGETS.md](TARGETS.md).

## ERD
```mermaid
erDiagram
    owner ||--o{ auth_session : has
    meal ||--|{ meal_item : contains
    saved_food ||--|{ saved_food_item : contains
    target_set { date effective_from PK }
    day_setting { date local_date PK }
    weight_log { date local_date PK }
    ai_daily_counter { date local_date PK }
    ai_usage_log { uuid id PK }
```

## Assumptions
Single owner; fixed zone; last write wins across phones; edits overwrite earlier values (no version history; accepted); `[CONFIRM]` rules in PRD §3 are assumed unless decided below. DB limits are storage limits; stricter AI bounds live in validation.

## Decisions (2026-11-25)
- Edits replace old values; removed records stay stored.
- Google sign-in, one allowed account. **Replaced 2026-11-26** by Google Authenticator codes (migration `0004`). **Sign-in was removed the same day and deferred:** `owner` and `auth_session` stay in the schema, unused.
- Required target inputs: weight, height, age, sex, daily activity, training frequency, duration and intensity, fat-loss rate. Body fat is optional. They stay in `jsonb` (except weight and height) until the rules are approved.
- Dates before the first target show no target.
- Removing a meal's last item is blocked; offer to remove the meal.
- Duplicate saved names (same `name_key`) are rejected. No saved-food removal.
- Units are free text with no conversion. AI usage records are kept.

**Target rules:** approved 2026-11-26 in [TARGETS.md](TARGETS.md) (`formula_version` `1`).
