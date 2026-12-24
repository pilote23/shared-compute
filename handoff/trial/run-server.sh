#!/bin/bash
# Throwaway Multica server from source, on 127.0.0.1:18080. Needs docker, go, git and root (daemons drop to TRIAL_USER).
set -e; cd "$(dirname "$0")"; export STATE=${STATE:-$PWD/state} BIN=${BIN:-$PWD/bin}; mkdir -p "$STATE" "$BIN"
if [ ! -x "$BIN/server" ]; then
  [ -d src ] || git clone -q --depth 1 -b "${MULTICA_TAG:-v0.17.3}" https://github.com/multica-ai/multica src
  for b in multica server migrate; do (cd src/server && go build -o "$BIN/$b" ./cmd/$b); done
fi
[ -x "$BIN/proxy" ] || go build -o "$BIN/proxy" proxy/main.go; [ -x "$BIN/fakeaccess" ] || go build -o "$BIN/fakeaccess" fakeaccess/main.go
id "${TRIAL_USER:=trialuser}" >/dev/null 2>&1 || useradd -M -s /bin/sh "$TRIAL_USER"
PW=$(openssl rand -hex 12)
docker rm -f multica-trial-pg >/dev/null 2>&1 || true
docker run -d --name multica-trial-pg -e POSTGRES_USER=multica -e POSTGRES_PASSWORD=$PW -e POSTGRES_DB=multica -p 127.0.0.1:55432:5432 pgvector/pgvector:pg17 >/dev/null
for i in $(seq 30); do docker exec multica-trial-pg psql -h 127.0.0.1 -U multica -c 'select 1' >/dev/null 2>&1 && break; sleep 1; done
cat > "$STATE/env.sh" <<X
export DATABASE_URL='postgres://multica:$PW@127.0.0.1:55432/multica?sslmode=disable' JWT_SECRET=$(openssl rand -hex 32)
export APP_ENV=development MULTICA_DEV_VERIFICATION_CODE=$(shuf -i 100000-999999 -n1) PORT=18080 DO_NOT_TRACK=1 ANALYTICS_DISABLED=true FRONTEND_ORIGIN=http://localhost:13000
X
chmod 600 "$STATE/env.sh"; . "$STATE/env.sh"
(cd "${SRC:-src}/server" && "$BIN/migrate" up >"$STATE/migrate.log" 2>&1)
(cd "${SRC:-src}/server" && exec setsid nohup "$BIN/server" >"$STATE/server.log" 2>&1 </dev/null) & sleep 5
pgrep -f "$BIN/server" | head -1 > "$STATE/server.pid"; curl -s --noproxy '*' 127.0.0.1:18080/healthz; echo
