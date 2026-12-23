# Linux Mint (2026-12-23)

Works on Linux Mint 27 "Adrien": Ubuntu 26.04 base, Cinnamon 6.8.7, X11 session. Tested in a VM built from Mint's own packages, with a real Cinnamon session driven only by fake keyboards (`tests/vm/cinnamon.py`). Not tried on a physical Mint machine.

| Part | On GNOME | On Cinnamon |
|---|---|---|
| Layout, service, `mlf` | The same code | The same code |
| App awareness and switch | Extension with a Quick Settings tile | Panel applet (`src/cinnamon/applet`) |
| Settings | Own window; GNOME takes no outside pages | A page in System Settings, under Hardware (`src/cinnamon/cs_macos_keyboard.py`) |
| Shortcuts | `org.gnome.*` | `org.cinnamon.desktop.keybindings` |
| Return renames | Nautilus add-on | Nemo add-on; needs `nemo-python`, which the installer adds |
| ⌥⌘Esc | System Monitor | The same; the installer adds `gnome-system-monitor` |

`scripts/user_setup.py` sets up every desktop it finds, so a machine with both works in both.

## Not tested

- **Mint 22.x** (Cinnamon 6.4 and 6.6, Ubuntu 24.04): keyd would come from its PPA. The overview shortcuts have other names there, so ⌃↑ and ⌃↓ may do nothing.
- **Cinnamon on Wayland.** The code doesn't depend on X11, but it hasn't been run there.
- **Xfce and MATE editions:** not supported. The installer stops before changing anything.

## Sources

- Packages: `packages.linuxmint.com` (adrien) and `archive.ubuntu.com` (resolute)
- [Linux Mint 27 released](https://ubuntuhandbook.org/index.php/2026/12/linux-mint-27-released-ubuntu-26-04-package-base-cinnamon-6-8/)
