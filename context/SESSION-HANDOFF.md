# Session handoff

**Last updated:** 2026-12-23 · **Latest session:** keyboard mode built and tested

> Rules for this file (assistant):
> - **First thing next session** always holds concrete, ordered steps (file, command, decision), never "continue the work".
> - Session blocks go newest first. Keep only the latest **two** here; move older ones to `docs/session-notes/YYYY-MM-DD-<topic>.md` and add a link under **Archive**.
> - Use absolute dates, PR numbers and commit SHAs. Record the owner's decisions in their own words (short quotes) *and* in the decision register.
> - Mark each item as **verified**, **not verified (why)** or **not done**.

## First thing next session

1. T-001 · Ask how the list in the tracker went after logging out and in.
2. Fix what came up, then record D-001 to D-004 as accepted or changed.
3. T-010 · Ask for the licence (D-010). T-011 · Ask whether to build the Linux Mint half.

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
- _none yet_
