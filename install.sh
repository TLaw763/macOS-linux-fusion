#!/usr/bin/env bash
# Install or remove the macOS keyboard mode. Run as your normal user; it asks for sudo.
#
#   bash install.sh               install or update
#   bash install.sh --uninstall   remove it and restore the previous setup
#
# Emergency stop for the keyboard remapping: hold Backspace + Escape + Enter.
set -Eeuo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LIB=/usr/local/lib/macos-linux-fusion
BACKUP=/var/lib/macos-linux-fusion/backup
OLD_DROP_IN=/etc/systemd/system/keyd.service.d/10-local-keybindings.conf
QUIRKS=/etc/libinput/local-overrides.quirks
CINNAMON_PAGES=/usr/share/cinnamon/cinnamon-settings/modules

# Installed path of each system file, so installing and removing can't drift apart.
declare -A FILES=(
  [service/mlf_keymap.py]=$LIB/mlf_keymap.py
  [service/mlf_keyboardd.py]=$LIB/mlf_keyboardd.py
  [service/mlf]=/usr/local/bin/mlf
  [data/mlf-keyboardd.service]=/etc/systemd/system/mlf-keyboardd.service
  [data/keyd-restart.conf]=/etc/systemd/system/keyd.service.d/20-macos-linux-fusion.conf
  [data/org.macoslinuxfusion.Keyboard1.conf]=/etc/dbus-1/system.d/org.macoslinuxfusion.Keyboard1.conf
  [data/org.macoslinuxfusion.Keyboard1.service]=/usr/local/share/dbus-1/system-services/org.macoslinuxfusion.Keyboard1.service
  [data/org.macoslinuxfusion.keyboard.policy]=/usr/share/polkit-1/actions/org.macoslinuxfusion.keyboard.policy
  [data/macos-linux-fusion-settings.desktop]=/usr/local/share/applications/macos-linux-fusion-settings.desktop
  [cinnamon/cs_macos_keyboard.py]=$CINNAMON_PAGES/cs_macos_keyboard.py
)

ensure_packages() {
  if ! command -v keyd.rvaiya >/dev/null && ! command -v keyd >/dev/null; then
    echo "==> Installing keyd"
    apt-get update
    # Ubuntu carries keyd itself from 26.04 on; the PPA covers 24.04.
    if ! apt-cache policy keyd | grep -q 'Candidate: [0-9]'; then
      add-apt-repository -y ppa:keyd-team/ppa
      apt-get update
    fi
    apt-get install -y keyd
  fi
  if ! python3 -c 'import gi' 2>/dev/null; then apt-get install -y python3-gi; fi
  if command -v cinnamon >/dev/null; then
    # Return renaming in Nemo, and a window for Option+Command+Esc. Everything else works without.
    if ! dpkg -s nemo-python >/dev/null 2>&1; then
      apt-get install -y nemo-python || echo "Note: without nemo-python, Return opens files instead of renaming them."
    fi
    if ! command -v gnome-system-monitor >/dev/null; then
      apt-get install -y gnome-system-monitor || echo "Note: without gnome-system-monitor, Option+Command+Esc does nothing."
    fi
  fi
}

root_install() {
  ensure_packages
  local src mode since
  trap 'trap - ERR; echo "Installation failed. Restoring the previous setup." >&2; root_uninstall; exit 1' ERR
  echo "==> System files"
  for src in "${!FILES[@]}"; do
    mode=0644
    case "$src" in service/mlf | service/mlf_keyboardd.py) mode=0755 ;; esac
    [[ "$src" != cinnamon/* || -d "$CINNAMON_PAGES" ]] || continue
    install -D -m "$mode" "$REPO/src/$src" "${FILES[$src]}"
  done

  # Another keyd config would claim the same keyboards. Set them aside, along with
  # the drop-in that copies the old config back before every keyd start.
  mkdir -p "$BACKUP/keyd"
  local conf
  for conf in /etc/keyd/*.conf; do
    [[ -e "$conf" && "$(basename "$conf")" != mlf-* ]] || continue
    echo "Setting aside $conf"
    mv "$conf" "$BACKUP/keyd/"
  done
  if [[ -e "$OLD_DROP_IN" ]]; then
    echo "Setting aside $OLD_DROP_IN"
    mv "$OLD_DROP_IN" "$BACKUP/"
  fi

  # libinput only pauses the touchpad while typing if it knows keyd's keyboard is built in.
  if [[ ! -e "$QUIRKS" ]]; then
    install -D -m 0644 "$REPO/src/data/libinput-keyd.quirks" "$QUIRKS"
    touch "$BACKUP/quirks-are-ours"
  elif ! grep -q "keyd virtual keyboard" "$QUIRKS"; then
    echo "Note: $QUIRKS has other content; add src/data/libinput-keyd.quirks to it by hand."
  fi

  echo "==> Starting"
  since="$(date '+%Y-%m-%d %H:%M:%S')"
  systemctl daemon-reload
  systemctl reload dbus
  systemctl enable --quiet keyd mlf-keyboardd
  systemctl restart keyd
  systemctl restart mlf-keyboardd
  sleep 1
  systemctl is-active --quiet keyd
  systemctl is-active --quiet mlf-keyboardd
  if journalctl -u keyd --since "$since" --no-pager | grep -E 'ERROR|failed to parse'; then false; fi
  trap - ERR
}

root_uninstall() {
  systemctl disable --now mlf-keyboardd 2>/dev/null || true
  local path
  for path in "${FILES[@]}"; do rm -f "$path"; done
  rm -f /etc/keyd/mlf-mac.conf /etc/keyd/mlf-pc.conf
  rm -rf "$LIB" /etc/macos-linux-fusion
  if [[ -e "$BACKUP/quirks-are-ours" ]]; then rm -f "$QUIRKS"; fi
  if compgen -G "$BACKUP/keyd/*.conf" >/dev/null; then mv "$BACKUP"/keyd/*.conf /etc/keyd/; fi
  if [[ -e "$BACKUP/$(basename "$OLD_DROP_IN")" ]]; then
    install -d "$(dirname "$OLD_DROP_IN")"
    mv "$BACKUP/$(basename "$OLD_DROP_IN")" "$OLD_DROP_IN"
  fi
  rm -rf /var/lib/macos-linux-fusion
  systemctl daemon-reload
  systemctl reload dbus
  systemctl restart keyd
  echo "Previous keyboard setup restored."
}

case "${1:-}" in
  --root-install) root_install ;;
  --root-uninstall) root_uninstall ;;
  "" | --uninstall)
    if [[ $EUID -eq 0 ]]; then
      echo "Run this as your normal user; it asks for sudo itself." >&2
      exit 1
    fi
    if [[ -z "${1:-}" ]]; then
      # Checked before anything changes: without the desktop half, ⌘Tab and terminals would be wrong.
      if ! command -v gnome-shell >/dev/null && ! command -v cinnamon >/dev/null; then
        echo "This needs GNOME (Zorin OS, Ubuntu) or Cinnamon (Linux Mint)." >&2
        exit 1
      fi
      sudo bash "$REPO/install.sh" --root-install
      "$REPO/scripts/user_setup.py" install "$REPO"
      echo
      echo "Done. Log out and back in to finish, then run: mlf doctor"
    else
      sudo bash "$REPO/install.sh" --root-uninstall
      "$REPO/scripts/user_setup.py" uninstall
      echo
      echo "Done. Log out and back in to finish."
    fi
    ;;
  *) sed -n '2,7p' "$0" | sed 's/^# \{0,1\}//'; exit 2 ;;
esac
