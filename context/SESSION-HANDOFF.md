# Session handoff

**Last updated:** 2026-12-24 · **Latest session:** Linux Mint, licence, macOS comparison

> Rules for this file (assistant):
> - **First thing next session** always holds concrete, ordered steps (file, command, decision), never "continue the work".
> - Session blocks go newest first. Keep only the latest **two** here; move older ones to `docs/session-notes/YYYY-MM-DD-<topic>.md` and add a link under **Archive**.
> - Use absolute dates, PR numbers and commit SHAs. Record the owner's decisions in their own words (short quotes) *and* in the decision register.
> - Mark each item as **verified**, **not verified (why)** or **not done**.

## First thing next session

1. PR #1 (full-screen desktops and the setup wizard) · The owner continues there. Merge `main` into `feat/T-020-fullscreen-spaces` first: `context/gotchas.md` and `docs/decision-register.md` conflict, and both sides stay. Then run its tests again, because the keyboard's `install.sh` and `scripts/user_setup.py` changed.
2. T-022 (on that branch) · ⌃⌘F now sends Super+F11, bound to the window manager's full screen, instead of F11.
3. T-001 · Ask how the list in the tracker went, and fix what came up. Then record D-001 to D-004 and D-012 as accepted or changed.
4. T-002 · Unit tests in CI; today it only checks the context files.

## Sessions

<!-- Copy this block to the top of this section at the end of each session.

### YYYY-MM-DD: <topic> (<machine>)

**Shipped**
- PR #N `<title>`: merged `<sha>` / open, waiting for review / draft

**Verified**
- <what ran and its result, e.g. "Build and typecheck clean; 14/14 unit tests passed">

**Not verified**
- <what didn't run and why, e.g. "Not checked on a phone: the owner will test tomorrow, checklist in PR #N">

**Owner decisions** (also in the register)
- D-0NN: "<owner's words>"

**Open / next**
- <items, with T-ids>

-->

### 2026-12-23: Linux Mint, licence, macOS comparison (MacBook)

**Shipped** (PR #2, merged 2026-12-24)
- Cinnamon applet, a page in Mint's System Settings, Nemo add-on, one setup script for both desktops.
- The gaps found against Apple's own list ([comparison](../docs/research/macos-comparison.md)), including ⇧⌘⌫ in Files, which could delete for good.
- MIT licence. `tests/setup.sh`, a Mint VM image, and tests that press the shortcuts in real GNOME and Cinnamon sessions.

**Verified**
- 15 Python tests on keyd 2.5.0 and 2.6.0; the app-matching test.
- GNOME 46, hidden desktop: extension, tile, settings, and 17 shortcut checks.
- Linux Mint 27 VM: installer and service; a Cinnamon session driven by a fake Apple keyboard, 64 checks in two halves; uninstalling restores every setting.
- This machine's own files in a VM; upgrading from the installed version and removing it restores the original settings.

**Not verified**
- On the MacBook: installed 2026-12-24 00:17 and `mlf doctor` is all `ok`, but the shortcuts haven't been tried there, and the new extension loads at the next login. A real Mint machine, Mint 22, Cinnamon on Wayland, Magic Keyboard over Bluetooth, suspend and resume.

**Owner decisions**
- D-010: "MIT license is fine". D-011: "yes build the mint version". D-012 is a proposal.

### 2026-12-23: research and keyboard mode (MacBook)

**Shipped** (first commit, public repo)
- Layout, system service, GNOME extension with settings window, `mlf` command, installer and uninstaller.

**Verified**
- 15 Python tests pass; the layout ones run on keyd 2.5.0's own engine. The app-matching test passes.
- VM with this machine's real files: installer, Apple/Magic/PC fake keyboards, hotplug, trackpad left alone, polkit refusing a user who isn't at the screen, on/off, restart, reinstall, uninstall restoring the old config exactly.
- The same VM test on Ubuntu 26.04, the base of Linux Mint 27 (Python 3.14, systemd 259, keyd 2.5.0).
- Hidden GNOME Shell 46: extension loads, contexts follow focus, tile and settings window work, disables cleanly.

**Not verified**
- Installed on the MacBook at 23:05, with keyd and the service active; the GNOME extension waits for the next login. Real Magic Keyboard over Bluetooth, the login screen, suspend and resume, and how it feels: T-001.
- Xorg sessions.

**Owner decisions**
- D-008: "Can you make a public repo for this". D-001 to D-004 are still proposals.

## Archive
- [2026-12-23: full-screen desktops and the setup wizard](../docs/session-notes/2026-12-23-fullscreen-and-wizard.md)
