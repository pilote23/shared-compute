#!/bin/bash
# Checks the Cloudflare service token without printing it. Run on the teammate's computer:
#   bash teammate/check-access.sh
cd "$(dirname "$0")"
ok=1
[[ "$(cat secrets/cf-id)" =~ ^[0-9a-f]{32}\.access$ ]] && echo "Client ID:     format OK" || { ok=; echo "Client ID:     WRONG FORMAT ($(wc -c < secrets/cf-id | tr -d ' ') characters; expected 39, ending in .access)"; }
[[ "$(cat secrets/cf-secret)" =~ ^(cfast_[0-9A-Za-z]{48}|[0-9a-f]{64})$ ]] && echo "Client Secret: format OK" || { ok=; echo "Client Secret: WRONG FORMAT ($(wc -c < secrets/cf-secret | tr -d ' ') characters; expected 54 starting with cfast_, or 64 for older tokens)"; }
# URL is only overridden in tests
fetch() { if [ -n "$URL" ]; then curl "$@" "$URL"; else docker compose -f compose.yml exec -T -u agent teammate curl "$@" http://127.0.0.1:19700/api/config; fi; }
head=$(fetch -s -m 20 -o /dev/null -D - | tr -d '\r')
code=$(printf '%s\n' "$head" | awk 'NR==1{print $2}')
meta=$(printf '%s\n' "$head" | sed -nE 's/^[Ll]ocation:.*[?&]meta=[^.&]*\.([^.&]*)\..*/\1/p' | tr '_-' '/+')
while [ -n "$meta" ] && [ $(( ${#meta} % 4 )) -ne 0 ]; do meta="$meta="; done
seen=$(printf %s "$meta" | base64 -d 2>/dev/null | grep -oE '"service_token_status":(true|false)' | cut -d: -f2)
echo "HTTP status:   ${code:-no answer}"
case "$code:$seen" in
  200:*) echo "=> Cloudflare lets this computer through." ;;
  *:true) echo "=> Cloudflare knows this token, but no policy on the multica application accepts it. Check the 'daemons' policy." ;;
  *:false) echo "=> Cloudflare does not recognise this token. Re-enter the Client ID and Secret, or create a new service token." ;;
  *) echo "=> Unexpected answer:"; printf '%s\n' "$head" | grep -iE '^(HTTP|server|cf-mitigated|content-type)' ;;
esac
