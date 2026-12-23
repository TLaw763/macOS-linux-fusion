#!/usr/bin/env bash
# Loads the extension in a second, invisible GNOME Shell with its own settings, home
# and D-Bus, focuses a few windows and takes screenshots. The running desktop is untouched.
#
#   bash tests/shell/run.sh [folder for screenshots]
#   MLF_PART=keys bash tests/shell/run.sh       presses the shortcuts the keyboard mode sends
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT="$(mkdir -p "${1:-/tmp}" && cd "${1:-/tmp}" && pwd)"
if [[ -z "${MLF_INNER:-}" ]]; then
  W="$(mktemp -d)"
  trap 'kill $(jobs -p) 2>/dev/null || true; fusermount3 -uz "$W/run/doc" 2>/dev/null || true; sleep 0.5; rm -rf "$W" 2>/dev/null || { sleep 1; rm -rf "$W"; }' EXIT
  mkdir -p "$W"/{home,run,svc}
  chmod 700 "$W/run"
  dbus-daemon --session --fork --print-address=1 --print-pid=1 > "$W/sysbus"
  { read -r addr; read -r pid; } < "$W/sysbus"
  export DBUS_SYSTEM_BUS_ADDRESS="$addr"
  python3 "$ROOT/tests/shell/fake_service.py" "$W/svc" &
  env -u WAYLAND_DISPLAY -u DISPLAY -u GNOME_SETUP_DISPLAY MLF_INNER="$W" HOME="$W/home" XDG_RUNTIME_DIR="$W/run" \
    XDG_CONFIG_HOME="$W/home/.config" XDG_DATA_HOME="$W/home/.local/share" XDG_STATE_HOME="$W/home/.local/state" \
    XDG_CACHE_HOME="$W/home/.cache" GSETTINGS_BACKEND=keyfile \
    dbus-run-session -- bash "$0" "$OUT" 2> "$W/session.log" || rc=$?
  kill "$pid"
  exit "${rc:-0}"
fi

W="$MLF_INNER"
python3 "$ROOT/scripts/user_setup.py" install "$ROOT"
gsettings set org.gnome.shell welcome-dialog-last-shown-version 999
# A tiny helper extension drives the shell from inside: open menus, take screenshots, quit.
D="$XDG_DATA_HOME/gnome-shell/extensions/driver@test"
mkdir -p "$D"
cp "$ROOT/tests/shell/driver.js" "$D/extension.js"
echo '{"uuid":"driver@test","name":"driver","description":"test driver","shell-version":["46"]}' > "$D/metadata.json"
gsettings set org.gnome.shell enabled-extensions "['macos-linux-fusion@tlaw763', 'driver@test']"
# GNOME groups windows into apps by their desktop files.
mkdir -p "$HOME/bin" "$XDG_DATA_HOME/applications"
for app in test.one test.two; do
  printf '[Desktop Entry]\nType=Application\nName=%s\nExec=true\n' "$app" > "$XDG_DATA_HOME/applications/$app.desktop"
done
printf '#!/bin/sh\ntouch ~/monitor\n' > "$HOME/bin/gnome-system-monitor"
chmod +x "$HOME/bin/gnome-system-monitor"
export PATH="$HOME/bin:$PATH" MLF_TYPED="$HOME/typed"
export MLF_OUT="$OUT" MLF_KEYD_LOG="$W/svc/keyd.log" MLF_STATE="$W/svc/state.json"
timeout -k 3 60 gnome-shell --headless --wayland --no-x11 --virtual-monitor 1280x900 > "$W/shell.log" 2>&1 &
shell=$!
# Runs the custom shortcuts, as in a real session.
(sleep 3; exec /usr/libexec/gsd-media-keys > "$W/media-keys.log" 2>&1) &
while kill -0 $shell 2>/dev/null; do
  if grep -q "Could not load extension" "$W/shell.log"; then kill $shell; fi     # no point waiting
  sleep 0.3
done
grep -E "MLF|macOS Keyboard|macos-linux-fusion" "$W/shell.log" || true
grep -q "MLF PASSED" "$W/shell.log" || { cp "$W/shell.log" "$OUT/shell.log"; echo "failed, see $OUT/shell.log"; exit 1; }
