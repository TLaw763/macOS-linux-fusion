# Would it work on Linux Mint? (2026-12-23)

Checked against Linux Mint 27 "Adrien" (December 2026): Ubuntu 26.04 base, Cinnamon 6.8, X11 by default with a supported Wayland session.

**Short answer:** the half that does the remapping works. The half that connects it to the desktop is written for GNOME and doesn't. `install.sh` stops on Mint before changing anything.

| Part | On Mint | How it was checked |
|---|---|---|
| Layout, keyd, hotplug, per-keyboard layout | Works | VM test on an Ubuntu 26.04 base with its own keyd 2.5.0-5 |
| System service, polkit, `mlf` command | Works | Same (Python 3.14, systemd 259, polkit 127) |
| Desktop shortcuts | Needs other settings | Cinnamon 6.8's own schemas |
| App awareness (terminals, Files, games) | Needs a Cinnamon extension | GNOME Shell extensions don't load in Cinnamon |
| Tile and settings window | Need a Cinnamon version | Same |
| Return renames in Files | Needs a Nemo version | Mint's file manager is Nemo |

Cinnamon itself has not been run. That needs a Mint machine or a full Mint VM.

## What the desktop half would take

Shortcuts, set in `org.cinnamon.desktop.keybindings` instead of GNOME's:

| Shortcut | We send | Cinnamon's default | Change |
|---|---|---|---|
| ⌘Tab | Super+Tab | Alt+Tab | Add ours |
| ⌘` | Super+` | Alt+` | Add ours |
| ⌘H, ⌘M | Super+H | none | Add ours |
| ⌃⌘Q | Super+L | Opens Looking Glass, the debugger; lock is Ctrl+Alt+L | Move Looking Glass, add ours |
| ⇧⌘3, ⇧⌘4 | Super+Shift+3, 4 | Print keys | Add ours |
| ⌃←, ⌃→ | Ctrl+Alt+arrows | The same | None |
| ⌃⌘ + left | Super+left | The same | None |
| ⇧⌘Q | Ctrl+Alt+Delete | The same | None |

Then a small Cinnamon extension that reports the focused window (Cinnamon has the same `focus-window` signal), a settings window that doesn't depend on GNOME's extension tool, and the Nemo extension. The service, layout and tests stay as they are.

Mint 22.x (Ubuntu 24.04) should be the same work, with keyd from its PPA. The Xfce and MATE editions would each need their own way of finding the focused window.

## Sources

- Packages: `packages.linuxmint.com` (adrien: `cinnamon-common` 6.8.7, `cinnamon-desktop-data` 6.8.4) and `archive.ubuntu.com` (resolute)
- [Linux Mint 27 released](https://ubuntuhandbook.org/index.php/2026/12/linux-mint-27-released-ubuntu-26-04-package-base-cinnamon-6-8/)
