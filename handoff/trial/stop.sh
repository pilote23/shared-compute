#!/bin/bash
cd "$(dirname "$0")"; STATE=${STATE:-$PWD/state}
for f in "$STATE"/server.pid "$STATE"/*/daemon.pid "$STATE"/proxy.pid "$STATE"/fakeaccess.pid; do [ -f "$f" ] && kill "$(cat "$f")" 2>/dev/null; done
docker rm -f multica-trial-pg >/dev/null 2>&1; echo stopped
