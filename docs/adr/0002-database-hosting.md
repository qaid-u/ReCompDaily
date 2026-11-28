# ADR-0002: Database and hosting

**Status:** Accepted with checks (2026-11-25); database changed from Neon to Supabase by owner decision (2026-11-26). Vercel content terms, Supabase terms and T-01 checks must pass before real data is stored

## Context
RM0 preferred; HTTPS needed; food records must not be lost; both phones share data.

## Decision
Vercel Hobby for the PWA and API; Supabase Free Postgres in Singapore, with the function in a nearby region. Take weekly encrypted dumps to the owner's computer and test restores. Previews never use production data.

Supabase is used **only as Postgres**:
- Supabase Auth, Storage and client libraries are not used. Only the backend connects. (App sign-in was removed and deferred on 2026-11-26.)
- Alembic stays the only way to change the schema, not the Supabase dashboard or its migration tools.
- **Turn the Data API off.** Supabase can serve tables in the `public` schema over HTTP, and projects that grant access by default expose a new table without row level security. This app does not need that API.
- The app connects through the transaction pooler (port 6543), with prepared statements off. Migrations and dumps use the session pooler (port 5432). Both poolers are IPv4; the free direct connection is IPv6, which Vercel does not support.
- Add `sslmode=require` to every hosted connection string.

## Alternative
Neon Free Postgres (the earlier choice). SQLite needs a host with a persistent disk, such as an owned always-on machine.

## Consequences
- No server to patch; free limits and terms can change.
- Free projects with low activity over 7 days may be paused. A paused project can be resumed from the dashboard for 90 days. Whether normal use of this app prevents pausing is unverified.
- Free projects have no backups to download, so independent dumps are required.
- Free limits: two active projects (paused ones don't count) and 500 MB of database per project, after which it becomes read-only.
- Second layer, in case the Data API is turned on again (migration `0003`): row level security on every table, with no policies. On Supabase it also removes the `anon` and `authenticated` roles' access to those tables, and their default access to tables and sequences that the migration role creates later. Downgrading does not give access back.
- **Every migration that adds a table must enable row level security on it**; a test fails otherwise.
- Not covered: PostgreSQL still lets any role run a new function by default. The app has none; revoke that access in the migration if one is added. `service_role`, which bypasses row level security and needs a secret key, is unchanged.
- Open: [DATA-MODEL.md](../DATA-MODEL.md) requires an app role with limited rights and a separate migration role. Check this with the pooler before food tables are added. That app role would not own the tables, so row level security would block it until policies are added for it.
- The app has no import; recovery is an operator database restore.
- Vercel Hobby is for personal or non-commercial use. Its terms also say Vercel may use Hobby "Your Content" for AI training. Owner decision (2026-11-25): opt out. The terms allow it through Team account settings; confirm it is done before storing real data. Whether training covered database or request data is not stated, nor is any effect on earlier data; other content and system-data rights remain.

## Sources
Supabase (documentation search, 2026-11-26):
- https://supabase.com/docs/guides/database/connecting-to-postgres
- https://supabase.com/docs/guides/api/securing-your-api
- https://supabase.com/docs/guides/platform/free-project-pausing
- https://supabase.com/docs/guides/deployment/going-into-prod
- https://supabase.com/docs/guides/platform/billing-faq
- https://supabase.com/docs/guides/platform/database-size
- https://supabase.com/docs/guides/platform/ipv4-address

Hosting (read through a research helper, 2026-11-25):
- https://vercel.com/legal/terms
- https://vercel.com/docs/functions/limitations
