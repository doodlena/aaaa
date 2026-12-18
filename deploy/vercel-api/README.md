# API on Vercel

Since 2026-12-12 the API runs on Vercel (project `lantern-api`, https://lantern-api-sigma.vercel.app) with a free Neon
Postgres database added through the Vercel Marketplace. It replaced Render, whose free database is deleted 30 days after
creation (that took the site down twice). The web app's `frontend/vercel.json` proxies `/api` here, so the browser stays
same-origin and session cookies keep working.

- **Deploy:** `sh deploy/vercel-api/deploy.sh` (needs `vercel login` with access to the team that owns `lantern-api`).
  Pushes to GitHub do not redeploy the API.
- **Migrations / new snapshots:** Render ran `foodaccess bootstrap` and `foodaccess load-data --if-changed` on every
  start. Run them by hand after a change to `backend/migrations` or `data/snapshots`, with `FOODACCESS_DATABASE_URL` set
  to the Neon `DATABASE_URL_UNPOOLED` and `FOODACCESS_SECRET_KEY` set to the production key.
- **Settings** (Vercel → lantern-api → Settings → Environment Variables): `FOODACCESS_DATABASE_URL` (Neon pooled URL),
  `FOODACCESS_SECRET_KEY`, `FOODACCESS_ENVIRONMENT=production`, `FOODACCESS_COOKIE_SECURE=true`,
  `FOODACCESS_CORS_ORIGINS`, `FOODACCESS_SHOW_SYNTHETIC=false`, `FOODACCESS_AUTO_REFRESH=false` (no background thread
  on serverless), `FOODACCESS_REPORTS_DIR=/tmp/reports`, `FOODACCESS_CACHE_DIR=/tmp/http-cache`, `CRON_SECRET`. Google sign-in needs `FOODACCESS_OIDC_ISSUER`,
  `FOODACCESS_OIDC_CLIENT_ID`, `FOODACCESS_OIDC_CLIENT_SECRET`, `FOODACCESS_OIDC_PROVIDER_NAME`,
  `FOODACCESS_OIDC_REDIRECT_URL` (the Render keys were lost; create a new Google OAuth client, redirect URI `https://aaaa-delta-eight.vercel.app/auth/callback`).
- **Backups:** the `BACKUP_DATABASE_URL` repository secret points at the Neon database (unpooled URL), so the daily
  backup and the Restore workflow work as before.
- **Daily refresh:** the in-process scheduler is off here. A Vercel cron job (`vercel.json`, 09:00 UTC, about 4–5 a.m.
  Eastern; the Hobby plan runs it at some point within that hour) calls `GET /api/cron/refresh` with
  `Authorization: Bearer $CRON_SECRET`. Without `CRON_SECRET` the route returns 404. Admin → "Refresh now" still works.
  Runs appear under Vercel → lantern-api → Settings → Cron Jobs, and their reports in the function logs.
