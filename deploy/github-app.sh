#!/bin/bash
# Saves the GitHub App's settings in Multica's .env and restarts the backend. Run on hp-small as pilote:
#   ./github-app.sh ~/key.pem
# Asks for the values, shows no secret, and deletes the key file once it is saved.
set -euo pipefail
D=${DIR:-/opt/multica}; pem=$(realpath "${1:?path to the private key file (.pem)}")
openssl pkey -in "$pem" -noout 2>/dev/null || { echo "$pem is not a valid private key"; exit 1; }
if grep -q '^GITHUB_APP_ID=' "$D/.env"; then echo "GitHub settings are already in $D/.env: edit that file instead"; exit 1; fi
read -rp  "App slug (end of https://github.com/apps/...): " slug
read -rp  "App ID (a number): " id
read -rp  "Client ID (starts with Iv): " cid
read -rsp "Client secret (hidden): " csec; echo
[[ $slug =~ ^[a-z0-9-]+$ && $id =~ ^[0-9]+$ && $cid =~ ^Iv[A-Za-z0-9.]+$ && $csec =~ ^[A-Za-z0-9_]{20,}$ ]] || { echo "one of the values looks wrong; nothing saved"; exit 1; }
umask 077
{ printf '\n# GitHub App\nGITHUB_APP_SLUG=%s\nGITHUB_APP_ID=%s\nGITHUB_APP_CLIENT_ID=%s\nGITHUB_APP_CLIENT_SECRET=%s\n' "$slug" "$id" "$cid" "$csec"
  printf 'GITHUB_WEBHOOK_SECRET=%s\n' "$(openssl rand -hex 32)"   # required by Multica even though webhooks are off
  printf 'GITHUB_APP_PRIVATE_KEY="%s"\n' "$(cat "$pem")"; } >> "$D/.env"
cd "$D"; docker compose config -q
shred -u "$pem"
[ -n "${NO_RESTART:-}" ] || docker compose up -d --wait backend
echo "saved"
