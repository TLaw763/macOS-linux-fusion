#!/usr/bin/env bash
# Clicks through the real wizard in an invisible GNOME Shell, with a stand-in for the keyboard
# installer and its own home. The running desktop and its settings are untouched.
#
#   bash tests/wizard/run.sh [folder for screenshots]
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
if [[ -z "${MLF_INNER:-}" ]]; then
  OUT="$(mkdir -p "${1:-/tmp}" && cd "${1:-/tmp}" && pwd)"
  W="$(mktemp -d)"
  trap 'fusermount3 -uz "$W/run/doc" 2>/dev/null || true; sleep 0.5; rm -rf "${W:?}" 2>/dev/null || { sleep 1; rm -rf "${W:?}"; }' EXIT
  mkdir -p "$W"/{home,run,repo,bin}
  chmod 700 "$W/run"
  cp -r "$ROOT"/{setup.sh,scripts,src} "$W/repo/"
  printf '#!/bin/bash\nset -e\necho "==> System files"\nsudo true\nsleep 1\necho "Keyboard $1 done"\n' > "$W/repo/install.sh"
  printf '#!/bin/bash\n[[ ! -e %q ]] || exit 126\nexec "$@"\n' "$W/refuse" > "$W/bin/pkexec"
  printf '#!/bin/bash\nexec "$@"\n' > "$W/bin/sudo"      # `--uninstall` uses the terminal's own
  chmod +x "$W/bin/"*
  env -u WAYLAND_DISPLAY -u DISPLAY -u GNOME_SETUP_DISPLAY MLF_INNER="$W" MLF_OUT="$OUT" GNOME_SHELL_SESSION_MODE=user PATH="$W/bin:$PATH" \
    HOME="$W/home" XDG_RUNTIME_DIR="$W/run" XDG_CONFIG_HOME="$W/home/.config" XDG_DATA_HOME="$W/home/.local/share" \
    XDG_STATE_HOME="$W/home/.local/state" XDG_CACHE_HOME="$W/home/.cache" GSETTINGS_BACKEND=keyfile \
    dbus-run-session -- bash "$0" 2> "$W/session.log" || { rc=$?; cp "$W/session.log" "$OUT/wizard-session.log"; echo "failed, see $OUT/wizard-session.log"; exit $rc; }
  exit
fi

W="$MLF_INNER"
# In a fresh, busy session GTK can wait a long time for the portal and accessibility services to
# start, and for the hidden screen to be drawn.
export GDK_DEBUG=no-portals GTK_A11Y=none GSK_RENDERER=cairo
gsettings set org.gnome.shell enabled-extensions "[]"
gsettings set org.gnome.shell welcome-dialog-last-shown-version 999
timeout -k 3 60 gnome-shell --headless --wayland --no-x11 --virtual-monitor 1280x900 > "$W/shell.log" 2>&1 &
shell=$!
trap 'kill $shell 2>/dev/null || true' EXIT
for _ in {1..100}; do [[ -S "$XDG_RUNTIME_DIR/wayland-0" ]] && break; sleep 0.1; done
export WAYLAND_DISPLAY=wayland-0
timeout 40 /usr/bin/python3 "$ROOT/tests/wizard/click.py" "$W/repo" "$W/refuse" "$MLF_OUT"

# The installed copy: starts, survives the original folder, and removes itself.
timeout 3 bash "$W/repo/setup.sh" && { echo "FAIL the wizard closed by itself"; exit 1; } || [[ $? -eq 124 ]]
echo "ok   setup.sh opens the wizard"
scripts="$XDG_DATA_HOME/macos-linux-fusion/app/scripts"
[[ -x "$scripts/user_setup.py" && $(ls -A "$scripts") == user_setup.py ]] || {
  echo "FAIL expected only the executable user_setup.py in the installed scripts folder"
  exit 1
}
echo "ok   the app includes only the setup helper from scripts"
entry="$XDG_DATA_HOME/applications/org.macoslinuxfusion.Setup.desktop"
desktop-file-validate "$entry"
rm -rf "$W/repo"
rc=0; timeout 3 sh -c "$(sed -n 's/^Exec=//p' "$entry")" || rc=$?
[[ $rc -eq 124 ]] && echo "ok   the app entry opens it without the original folder"
bash "$XDG_DATA_HOME/macos-linux-fusion/app/setup.sh" --uninstall > /dev/null
[[ ! -e "$entry" && ! -e "$XDG_DATA_HOME/macos-linux-fusion" ]] && echo "ok   --uninstall removes the app"
