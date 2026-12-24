#!/bin/bash
# Installs or updates Multica in /opt/multica. Run on hp-small as pilote, from the deploy folder:
#   ./install.sh you@example.com[,teammate@example.com]
# Keeps an existing .env, so secrets are generated only once.
set -euo pipefail
cd "$(dirname "$0")"; D=/opt/multica
sudo install -d -o pilote -g pilote -m 750 $D
install -m 644 docker-compose.yml docker-compose.override.yml $D/
if [ ! -e $D/.env ]; then
  : "${1:?email addresses allowed to sign in}"
  (umask 077; sed -e "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$(openssl rand -hex 24)/" \
      -e "s/^JWT_SECRET=.*/JWT_SECRET=$(openssl rand -hex 32)/" -e "s/__TEAM_EMAILS__/$1/" env.template > $D/.env)
fi
cd $D
docker compose config -q
if docker compose config | grep 'host_ip:' | grep -v '127.0.0.1'; then echo "a port is not on 127.0.0.1"; exit 1; fi
docker compose pull -q
docker compose up -d --wait --wait-timeout 240
