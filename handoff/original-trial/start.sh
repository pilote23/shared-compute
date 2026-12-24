u=$1; P=""; [ $u = b ] && P="--profile b"
cd /tmp/trial; setsid setpriv --reuid=trialuser --regid=trialuser --clear-groups env -i HOME=/tmp/trial/$u/home PATH=/tmp/trial/$u/bin:/usr/bin:/bin SHELL=/bin/sh NO_PROXY=localhost,127.0.0.1 MULTICA_SERVER_URL=ws://localhost:18080/ws MULTICA_DAEMON_ID=trial-$u ./multica $P daemon start --foreground --no-auto-update --device-name machine-$u > $u/daemon.log 2>&1 &
echo $! > $u/daemon.pid
