# ADR-0002: Database and hosting

**Status:** Accepted with checks (2026-11-25); Vercel content terms and T-01 checks must pass before real data is stored

## Context
RM0 preferred; HTTPS needed; food records must not be lost; both phones share data.

## Decision
Vercel Hobby for the PWA and API; Neon Free Postgres in Singapore, with the function in a nearby region. Take weekly encrypted dumps to the owner's computer and test restores. Previews never use production data.

## Alternative
Render Free with Neon (slow wake-up). SQLite needs a host with a persistent disk, such as an owned always-on machine.

## Consequences
- No server to patch; free limits and terms can change.
- Neon Free restore history is at most 6 hours, so independent dumps are required.
- The app has no import; recovery is an operator database restore.
- Vercel Hobby is for personal or non-commercial use. Its terms also say Vercel may use Hobby "Your Content" for AI training. Owner decision (2026-11-25): opt out. The terms allow it through Team account settings; confirm it is done before storing real data. Whether training covered database or request data is not stated, nor is any effect on earlier data; other content and system-data rights remain.

## Sources (read through a research helper, 2026-11-25)
- https://vercel.com/legal/terms
- https://vercel.com/docs/functions/limitations
- https://neon.com/docs/introduction/plans
- https://render.com/docs/free
