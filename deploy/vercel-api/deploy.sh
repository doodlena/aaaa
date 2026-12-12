#!/bin/sh
# Deploy the API to Vercel (project "lantern-api") from the committed code. Usage: sh deploy/vercel-api/deploy.sh
# Builds a clean folder from `git archive HEAD` (backend, config, data) plus this directory's files, then deploys it.
set -e
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
git -C "$root" archive HEAD backend config data | tar -x -C "$out"
rm -rf "$out/backend/tests" "$out/backend/graphify-out"
cp "$here/index.py" "$here/vercel.json" "$here/requirements.txt" "$here/.python-version" "$here/.vercelignore" "$out/"
cd "$out"
vercel link --yes --project lantern-api ${VERCEL_SCOPE:+--scope "$VERCEL_SCOPE"} >/dev/null
vercel deploy --prod --yes
