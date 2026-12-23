#!/usr/bin/env bash
# Tries the full-screen extension in invisible GNOME Shells with their own settings, home and
# D-Bus, one per scenario, side by side. The running desktop is untouched.
#
#   bash tests/fullscreen/run.sh [folder for screenshots] [scenario...]
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
UUID=macos-linux-fusion-fullscreen@tlaw763
declare -A WITH=([drag]=zorin-tiling-shell@zorinos.com [taskbar]=zorin-taskbar@zorinos.com)

if [[ -z "${MLF_INNER:-}" ]]; then
  OUT="$(mkdir -p "${1:-/tmp}" && cd "${1:-/tmp}" && pwd)"
  shift || true
  scenarios=("$@")
  [[ $# -gt 0 ]] || scenarios=(multitask f11 button bar windows drag taskbar monitors)
  W="$(mktemp -d)"
  trap 'for d in "$W"/*/run/doc; do fusermount3 -uz "$d" 2>/dev/null || true; done; sleep 0.5; rm -rf "${W:?}" 2>/dev/null || { sleep 1; rm -rf "${W:?}"; }' EXIT
  pids=()
  for s in "${scenarios[@]}"; do
    # Each desktop uses file watchers, and there are only 128 per user, shared with the real desktop.
    while [[ $(jobs -rp | wc -l) -ge 3 ]]; do wait -n || true; done
    mkdir -p "$W/$s"/{home,run}
    chmod 700 "$W/$s/run"
    # A plain GNOME session is much lighter. The first two scenarios run in this machine's own kind.
    case "$s" in button | bar) mode="${GNOME_SHELL_SESSION_MODE:-user}" ;; *) mode=user ;; esac
    env -u WAYLAND_DISPLAY -u DISPLAY -u GNOME_SETUP_DISPLAY MLF_INNER="$W/$s" MLF_OUT="$OUT" MLF_SCENARIO="$s" GNOME_SHELL_SESSION_MODE="$mode" \
      HOME="$W/$s/home" XDG_RUNTIME_DIR="$W/$s/run" XDG_CONFIG_HOME="$W/$s/home/.config" \
      XDG_DATA_HOME="$W/$s/home/.local/share" XDG_STATE_HOME="$W/$s/home/.local/state" \
      XDG_CACHE_HOME="$W/$s/home/.cache" GSETTINGS_BACKEND=keyfile \
      dbus-run-session -- bash "$0" > "$W/$s/result" 2> "$W/$s/session.log" &
    pids+=($!)
  done
  rc=0
  for i in "${!pids[@]}"; do
    wait "${pids[i]}" || rc=1
    echo "== ${scenarios[i]}"
    grep -E '^(ok|FAIL|skipped|failed)|JS ERROR' "$W/${scenarios[i]}/result" || true
  done
  exit $rc
fi

W="$MLF_INNER"
E="$XDG_DATA_HOME/gnome-shell/extensions"
# In a fresh, busy session GTK can wait a long time for the portal and accessibility services to
# start, and for the hidden screen to be drawn.
export GDK_DEBUG=no-portals GTK_A11Y=none GSK_RENDERER=cairo
with="${WITH[$MLF_SCENARIO]:-}"
if [[ -n "$with" && ! -d "/usr/share/gnome-shell/extensions/$with" ]]; then
  echo "skipped: $with is not installed"
  exit 0
fi
mkdir -p "$E/driver@test"
cp -r "$ROOT/src/fullscreen" "$E/$UUID"
cp "$ROOT/tests/fullscreen/driver.js" "$E/driver@test/extension.js"
echo '{"uuid":"driver@test","name":"driver","description":"test driver","shell-version":["46"]}' > "$E/driver@test/metadata.json"
gsettings set org.gnome.shell welcome-dialog-last-shown-version 999
gsettings set org.gnome.desktop.wm.preferences button-layout 'appmenu:minimize,maximize,close'
gsettings set org.gnome.mutter dynamic-workspaces true
gsettings set org.gnome.desktop.wm.keybindings toggle-fullscreen "['<Super>F11']"     # what Control+Command+F sends
gsettings set org.gnome.shell enabled-extensions "[${with:+'$with', }'$UUID', 'driver@test']"
screens=(--virtual-monitor 1280x900)
[[ "$MLF_SCENARIO" != monitors ]] || screens+=(--virtual-monitor 1280x900)
timeout -k 3 60 gnome-shell --headless --wayland --no-x11 "${screens[@]}" > "$W/shell.log" 2>&1 || true
sed -n 's/.*MLF \(ok\|FAIL\)/\1/p' "$W/shell.log"
# An error with our own files in its trace is a failure, even if every check passed. GNOME's workspace
# animation and Zorin's tiling log errors of their own here, with or without this extension.
if ! grep -q "MLF PASSED" "$W/shell.log" || grep -E "MLF FAILED|$UUID/" "$W/shell.log"; then
  cp "$W/shell.log" "$MLF_OUT/$MLF_SCENARIO-shell.log"
  echo "failed, see $MLF_OUT/$MLF_SCENARIO-shell.log"
  exit 1
fi
