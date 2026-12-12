#!/usr/bin/env bash
# Run only on a disposable Linux CI runner after installing the verified DEB.
set -euo pipefail
export GDK_BACKEND=x11
export NO_AT_BRIDGE=1
timeout --kill-after=5s 45s xvfb-run -a dbus-run-session -- bash -euo pipefail -c '
  farsiintegrity-desktop > native-startup.log 2>&1 &
  pid=$!
  cleanup() {
    kill "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
  }
  trap cleanup EXIT
  for ((i=0;i<60;i++)); do
    if ! kill -0 "$pid" 2>/dev/null; then
      echo "Native application exited before presenting its window" >&2
      exit 1
    fi
    if xdotool search --all --onlyvisible --pid "$pid" --name "^FarsiIntegrity Studio$" >/dev/null 2>&1; then
      sleep 1
      kill -0 "$pid"
      echo "Installed native application presented its expected window"
      exit 0
    fi
    sleep 0.5
  done
  echo "Native application window was not found within the deadline" >&2
  exit 1
'
