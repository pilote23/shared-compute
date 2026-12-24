#!/bin/bash
# Starts as root only to hand each process to its own user; nothing below keeps running as root except this script.
set -euo pipefail
umask 077
# /root is closed to other users, so the mounted token files are out of the agents' reach.
install -d -o cfproxy -g cfproxy -m 700 /run/cf
install -o cfproxy -g cfproxy -m 400 /root/cf/cf-id /root/cf/cf-secret /run/cf/
install -d -o agent -g agent -m 700 /home/agent

as() { local u=$1; shift; setpriv --reuid="$u" --regid="$u" --clear-groups --no-new-privs --inh-caps=-all --bounding-set=-all "$@"; }

as cfproxy env -i LISTEN=127.0.0.1:19700 UPSTREAM="$UPSTREAM" \
  CF_ACCESS_CLIENT_ID_FILE=/run/cf/cf-id CF_ACCESS_CLIENT_SECRET_FILE=/run/cf/cf-secret /usr/local/bin/cf-proxy &

daemon() {
  # Not "multica auth status": it exits 0 even without a login.
  until grep -qs '"token"' /home/agent/.multica/config.json; do
    echo "waiting for the Multica login (see teammate/README.md)"; sleep 15
  done
  exec setpriv --reuid=agent --regid=agent --clear-groups --no-new-privs --inh-caps=-all --bounding-set=-all \
    env HOME=/home/agent multica daemon start --foreground --no-auto-update --max-concurrent-tasks 1 --device-name "$DEVICE_NAME"
}
daemon &

# If either one stops, stop the container and let Docker restart both.
wait -n
exit 1
