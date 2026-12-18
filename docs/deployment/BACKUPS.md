# Database backups

The live database is a free Neon Postgres database in the Vercel project `lantern-api` (since 2026-12-12; see
`deploy/vercel-api/README.md`). It holds accounts, saved places, provider posts and reports. A copy is taken every day
and kept in private storage.

- **What runs:** `.github/workflows/backup.yml`, every day at 08:17 UTC and on demand (Actions → Database backup →
  Run workflow).
- **What it does:** dumps the whole database, encrypts the file with a passphrase, uploads it to a Backblaze B2 bucket
  as `backups/lantern-<date>-<time>.dump.gpg`, and removes backups older than 7 days.
- **What it never does:** commit the dump to this repository or attach it to the workflow run. The repository is
  public; the backup contains email addresses and password hashes.

## One-time setup

### 1. Backblaze B2

1. Keep the bucket **Private**.
2. Bucket → **Lifecycle Settings** → **Keep only the last version of the file**. Without this, files the workflow
   deletes are only hidden and stay in the bucket.
3. **Application Keys → Add a New Application Key**: allow access to **this bucket only**, type **Read and Write**.
   Copy the `keyID` and `applicationKey` (the key is shown once).
4. Note the bucket's **Endpoint** (bucket details), for example `s3.us-east-005.backblazeb2.com`.

### 2. Neon

Vercel → lantern-api → **Storage** → copy `DATABASE_URL_UNPOOLED` (or run `vercel env pull`).

### 3. GitHub repository secrets

Repository → **Settings → Secrets and variables → Actions → New repository secret**. Add all six:

| Secret | Value |
|---|---|
| `BACKUP_DATABASE_URL` | Neon `DATABASE_URL_UNPOOLED` |
| `BACKUP_PASSPHRASE` | A long random passphrase you make up. **Save a copy outside GitHub** (a password manager): GitHub never shows it again, and a backup cannot be opened without it. |
| `B2_KEY_ID` | Backblaze `keyID` |
| `B2_APPLICATION_KEY` | Backblaze `applicationKey` |
| `B2_BUCKET` | Bucket name |
| `B2_ENDPOINT` | Bucket endpoint, without `https://` |

Then run the workflow once by hand and check that a file appears in the bucket.

Also keep a copy of the `FOODACCESS_SECRET_KEY` from Vercel → lantern-api → Settings → Environment Variables with the passphrase. Search preferences and saved places inside
the backup are encrypted with it; a restored database is only fully readable with the same key.

## Restoring

Needed: the backup file (download it from the bucket), the passphrase, Docker and `gpg`.

1. In Neon (Vercel → lantern-api → Storage), create the new database or pick the one to overwrite, and copy its unpooled
   connection string.
2. Restore when few people are using the site, so little is written during the restore.
3. Run:
   ```bash
   PGSSLMODE=require scripts/restore-backup.sh lantern-<date>-<time>.dump.gpg "<unpooled connection string>"
   ```
   It shows the target, asks you to type the database name, then asks for the passphrase.
4. If it is a new database, point `lantern-api` at it (`FOODACCESS_DATABASE_URL` in Vercel), make sure
   `FOODACCESS_SECRET_KEY` is the same value as before, and redeploy (`sh deploy/vercel-api/deploy.sh`).

The restore empties the target and loads the backup in a single transaction: if any step fails, the database is left
exactly as it was. Everything written after the backup was taken is not in it (up to a day).

## Limits

- A deleted account remains in older backup files until they age out (7 days).
- GitHub pauses scheduled workflows in a repository with no activity for 60 days; re-enable it under Actions if that
  happens.
- The dump is made with PostgreSQL 18 tools (the Neon database runs PostgreSQL 18). If the database is moved to a newer
  major version, raise `PG_IMAGE` in both workflows and the restore script.
