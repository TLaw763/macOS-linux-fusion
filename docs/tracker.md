# Tracker

Every work item lives here. The handoff points to items by ID and doesn't repeat them.

## How to use

- **ID:** `T-NNN`, never reused.
- **Type:** `feat` · `fix` · `spike` (research or prototype) · `docs` · `build` · `test` · `chore` · `decision` (an item whose output is a register entry).
- **Priority:** `P0` (blocks everything) · `P1` (this phase) · `P2` (next) · `P3` (someday).
- **Status:** `todo` · `in progress` · `blocked` (say on what) · `review` (PR open) · `owner-test` (waiting for the owner to check it) · `done`.
- **Who:** `AI` (the assistant can do it alone) · `Owner` (needs the owner: a decision, a manual check, accounts, money) · `Both`.
- **Link:** PR, D-number, or phase doc.
- When an item is done, move it to **Done** with the date and the merged PR or SHA.
- New ideas go in **Inbox / ideas** until they're triaged into a priority. Triaging is quick; ask the owner during `/whats-next` if it's unclear.

## Active

| ID | Item | Type | Pri | Status | Who | Link | Notes |
|---|---|---|---|---|---|---|---|
| T-001 | Try it on the MacBook | test | P0 | owner-test | Owner | [README](../README.md) | Installed 2026-12-24 00:17. Left: log out and in, `mlf doctor`, then: ⌥G types ©, F3, F4, ⇧⌘3, ⌘C/⌘V in Brave and Terminal, ⌃C in Terminal, ⌘Tab held, ⌘Space, ⌘click in Files, ⌥← in a text field, ⌃← workspaces, Magic Keyboard over Bluetooth, lock screen, suspend and resume |
| T-002 | CI job for the unit tests | build | P1 | todo | AI | | |
| T-003 | Point the older setup project at this one | docs | P1 | blocked | AI | | After T-001. Its keyboard installers would put the old config back |
| T-012 | Try it on a real Linux Mint machine | test | P2 | todo | Owner | [research](research/linux-mint.md) | Only a VM so far; Mint 22 and Wayland untested |
| T-004 | Install on the desktop machine | test | P2 | todo | Owner | | It may run Xorg; the extension is only tested on Wayland |
| T-020 | Full-screen desktops | feat | P1 | review | Both | [research](research/fullscreen.md) | Left for the owner, after installing: Brave, Files, T3 Code and an older (X11) app; how hard the push at the top should be; a video; lock and unlock; three-finger swipes |
| T-021 | Setup wizard | feat | P1 | review | Both | | Left for the owner: the real password dialog |
| T-022 | ⌃⌘F should do what the maximise button does | feat | P2 | blocked | AI | | It sends F11 today, so browsers lose their tabs. After the keyboard work and T-020 are merged |
| T-023 | Full-screen desktops on Linux Mint (Cinnamon) | feat | P3 | todo | AI | | The wizard shows it as unavailable there |

## Inbox / ideas

| ID | Idea | Raised (date, by) | Notes |
|---|---|---|---|
| T-006 | Globe/Fn key (emoji, input source) | 2026-12-23, AI | keyd drops codes above 255; needs keyd or driver work |
| T-007 | Choose an app's type in the settings window | 2026-12-23, AI | Today: `apps.json` |
| T-008 | More macOS features: global menu bar, Quick Look, trackpad gestures, hot corners | 2026-12-23, owner: "later we can try port over more mac os features" | Owner picks |

## Done

| ID | Item | Done (date) | PR / SHA |
|---|---|---|---|
| T-010 | MIT licence | 2026-12-23 | PR #2 |
| T-011 | Linux Mint (Cinnamon) support | 2026-12-23 | PR #2 |
| T-005 | Special characters on Option | 2026-12-23 | PR #2 |
| T-013 | Comparison with macOS, and what it turned up | 2026-12-23 | PR #2, [page](research/macos-comparison.md) |
| T-009 | Research, keyboard mode, settings, installer and tests | 2026-12-23 | first commit |
