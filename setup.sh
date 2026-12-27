#!/usr/bin/env bash
# Install the app and pick which macOS features to add. Run as your normal user.
#
#   bash setup.sh               install or update the app, then open the wizard
#   bash setup.sh --uninstall   remove every feature, then the app
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
APP="$DATA/macos-linux-fusion/app"
ENTRY="$DATA/applications/org.macoslinuxfusion.Setup.desktop"

if [[ $EUID -eq 0 ]]; then
  echo "Run this as your normal user; it asks for your password itself." >&2
  exit 1
fi

case "${1:-}" in
  "")
    if ! /usr/bin/python3 -c 'import gi; gi.require_version("Adw", "1"); from gi.repository import Adw' 2>/dev/null; then
      echo "The wizard needs two packages. Install them, then run this again:" >&2
      echo "  sudo apt install python3-gi gir1.2-adw-1" >&2
      exit 1
    fi
    # A copy, so that features can be changed later even if this folder is gone.
    if [[ "$REPO" != "$APP" ]]; then
      rm -rf "${APP:?}"
      mkdir -p "$APP/scripts"
      cp -r "$REPO"/{setup.sh,install.sh,src} "$APP/"
      cp "$REPO/scripts/user_setup.py" "$APP/scripts/"
    fi
    mkdir -p "$(dirname "$ENTRY")"
    cat > "$ENTRY" <<DESKTOP
[Desktop Entry]
Type=Application
Name=macOS Features
Comment=Add or remove macOS features
Exec=/usr/bin/python3 "$APP/src/wizard/wizard.py" --manage
Icon=preferences-desktop
Categories=Settings;
Keywords=mac;macos;keyboard;full screen;fusion;
DESKTOP
    exec /usr/bin/python3 "$APP/src/wizard/wizard.py"
    ;;
  --uninstall)
    features() { /usr/bin/python3 -I "$REPO/src/wizard/features.py" "$@"; }
    if ! features list | grep -Eq "^keyboard +absent"; then features remove keyboard; fi
    features remove fullscreen      # also when it was only switched off, which counts as absent
    rm -rf "${APP:?}" "$ENTRY"
    rmdir "$(dirname "$APP")" 2>/dev/null || true
    echo "Removed. Log out and back in to finish."
    ;;
  *) sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; exit 2 ;;
esac
