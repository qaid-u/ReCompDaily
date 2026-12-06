# T-01 checks (started 2026-12-06)

Status of each check in [TASKS.md](TASKS.md) T-01. **Provider changed to Gemini Free on 2026-12-06 (owner); checks 5 to 11 below were written for Groq and are redone for Gemini, with Groq and Cloudflare kept as fallbacks.** Desk research is from official pages read by a research helper on 2026-12-06; nothing was signed up for or called. **T-01 stays unticked.**

| # | Check | Status | Finding / next step |
|---|---|---|---|
| 1 | Vercel model-training opt-out | **Owner action, open** | Hobby is opted in by default. Opt out in Team Settings → Data Preferences (label from the changelog, not seen in the dashboard). Data shared earlier can't be recalled. Source: vercel.com/legal/terms (2026-10-19). Owner confirms when done. |
| 2 | Single-project routing | Config matches docs, **not tested behind the login** | `vercel.json` uses `services` plus rewrites, the shape in vercel.com/docs/services (Beta on all plans). Needs a check from a logged-in browser: `/` serves the app, `/api/v1/health` serves FastAPI. Do not use `vercel curl` (it makes a bypass link). |
| 3 | Temporary filesystem | Probable | Read-only except `/tmp` (500 MB, per instance, not persistent), from a search summary, page not opened. Fits the "never store photos" rule. |
| 4 | Function limits | Confirmed | Hobby: 300 s max, 4.5 MB request body, 2 GB memory, 500 MB Python bundle. PRD's 60 s function limit and 2 MB photo cap fit. |
| 5 | Groq free quota | **Unverified as Free-tier** | `qwen/qwen3.8-27b` is listed as **Preview** (30 RPM, 1K requests/day, 8K tokens/min, 200K tokens/day), but the page calls these the Developer plan base limits. Read console.groq.com/settings/limits while logged in. 20 calls/day cap fits either way. A Preview model may be withdrawn. |
| 6 | Image + strict schema | **Unverified together** | Model is listed for image input and for `strict: true`, but no page shows both in one request. Needs one live call with a fake meal photo (also tests base64 data URL, 3 images max, 20 MB max). |
| 7 | Groq data terms | Confirmed | No training on inputs or outputs (Services Agreement §4.2, 2026-06-22). No inference retention by default; reliability logs up to 30 days, opt-out in Data Controls. |
| 8 | "Not for consumer use" | **Open, owner judged acceptable** | The agreement doesn't define it. Groq has not confirmed this app qualifies (PRD §7). |
| 9 | Payment method | Unverified | Docs don't say. Check at sign-up that none is required (TH-04). |
| 10 | Retries off | Confirmed | `Groq(max_retries=0)`; the SDK default is 2. |
| 11 | Local-dish quality | Not started | Needs a Groq key and fake meal text and photos of Malaysian dishes. |
| 12 | Cold starts | Not started | Needs timing from a logged-in session, or local only, which proves nothing about Vercel. |
| 13 | Vercel Hobby use | Confirmed | Personal, non-commercial only; 100 GB transfer, 1M invocations a month; over that the team can be paused. |

## Needs the owner
1. Opt out of model training (check 1) and say so here.
2. Create a Gemini API key in Google AI Studio yourself, without paying, and read your free limits there. Never paste the key into chat or the repository; give it to me only as a local environment variable.
3. Load the deployed app logged in and report whether `/` and `/api/v1/health` both work (check 2), or run the timing for check 12 there.

## Can do next once a key exists
A throwaway script in the scratchpad, outside the repository, calling Gemini with fake meals and generated food images: schema plus image, quota headers, quality on local dishes, response times. No retries, no stored images.

## Gemini (chosen 2026-12-06)
| Check | Status |
|---|---|
| Malaysia | Listed on aistudio.google.com/docs/available-regions; the page does not mention the free tier. Confirm at signup. |
| Model | `gemini-3.5-flash-lite` (owner, 2026-12-06), Stable, no access restriction shown. Fallback `gemini-2.5-flash-lite` (access limited to past users). Check: image + schema, default and chosen thinking level, output cap (thinking tokens count), and accuracy on fake meal photos. |
| Free quota | Unverified. Read the limits in AI Studio; Google says they are not guaranteed. |
| Image + JSON schema | Schema supported (`minLength`/`maxLength` ignored); with images unverified. Needs one live call with a fake meal photo. |
| Data terms | Free tier: input used to improve products, may be human-reviewed, no retention period stated. **Fake data only.** Owner to confirm the business-use wording does not block a personal app. |
| Payment | Not needed for the free tier; some projects "need verification". |
| Retries | Set none in the client; check how the Google SDK is configured before use. |
| Local-dish quality, cold starts | Not started (need a key). |

Moving to real meals needs a provider change (Cloudflare, Groq) or Gemini paid tier first.
