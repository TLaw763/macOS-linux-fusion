# Tracker

Every work item lives here. Notes and the handoff point to items by ID and don't repeat them.

## How to use

- **ID:** project code, area and number: `APP-PAY-05`; a step of it is `APP-PAY-05.1`. Never changed or reused ([naming](process/naming.md)).
- **Item:** a short title, about 60 characters. The detail goes under **Notes**.
- **Order of the rows:** the order the owner agreed, which decides between tasks that rank the same. A new task goes below the others of its priority. Changing a priority, urgency, due date or the order needs the owner's yes ([grill](process/grill.md)).
- **Type:** `feat` · `fix` · `spike` (research or prototype) · `docs` · `build` · `test` · `chore` · `decision` (an item whose output is a register entry).
- **Priority:** `P0` (blocks everything) · `P1` (this phase) · `P2` (next) · `P3` (someday).
- **Urgency:** `now` · `soon` · `whenever` (or empty). The assistant suggests it when it logs a task; the owner can overrule it.
- **Due:** `YYYY-MM-DD`, only for a real deadline. It counts as `soon` from 14 days before and as `now` from 3 days before.
- **Status:** `todo` · `in progress` · `blocked` (something outside the tracker is in the way: say what) · `review` (PR open) · `owner-test` (waiting for the owner to check it) · `done`.
- **Who:** `AI` (the assistant can do it alone) · `Owner` (needs the owner: a decision, a manual check, accounts, money) · `Both`.
- **Needs:** what must be true before it can start, separated by commas: `APP-IMP-02` (that task is done) · `D-007` (that decision is accepted) · `from 2027-01-10` (not before that date) · `machine: macos` (a hostname, or `macos`, `linux` or `windows`). Anything else counts as unmet until you remove it. A task waiting on another one stays `todo`: it frees up by itself.
- **Branch:** the branch that has claimed the task. A branch with the task's ID in its name (`feat/APP-IMP-02-csv-import`) counts as a claim too.
- **Link:** PR, D-number, or phase doc. The task's own note is `docs/tasks/<ID>.md`.
- **What's next** isn't written here: `bash scripts/next-task.sh` works it out. "Do APP-IMP-02 next" goes in the **Pin** line, one task at most.
- When an item is done, `bash scripts/archive.sh APP-IMP-02 "#34"` moves it to **Done** and its note and plan to `archive/`.
- New ideas go in **Inbox / ideas** until they're triaged into a priority. Triaging is quick; ask the owner during `/whats-next` if it's unclear.

## Project code and areas

**Project code:** MLF

**Ranking agreed:** _not yet_

| Code | Area |
|---|---|
| FND | Foundation: setup, tools, project-wide work |

## Active

**Pin:** _none_

| ID | Item | Type | Pri | Urgency | Due | Status | Who | Needs | Branch | Link | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T-001 | Try it on the MacBook | test | P0 | | | owner-test | Owner | | | [README](../README.md) | Installed 2026-12-24 00:17. Left: log out and in, `mlf doctor`, then: ⌥G types ©, F3, F4, ⇧⌘3, ⌘C/⌘V in Brave and Terminal, ⌃C in Terminal, ⌘Tab held, ⌘Space, ⌘click in Files, ⌥← in a text field, ⌃← workspaces, Magic Keyboard over Bluetooth, lock screen, suspend and resume |
| T-002 | CI job for the unit tests | build | P1 | | | todo | AI | | | | CI currently runs only the context check |
| T-003 | Point the older setup project at this one | docs | P1 | | | todo | AI | T-001 | | | Its keyboard installers would put the old config back |
| T-012 | Try it on a real Linux Mint machine | test | P2 | | | todo | Owner | | | [research](research/linux-mint.md) | Only a VM so far; Mint 22 and Wayland untested |
| T-004 | Install on the desktop machine | test | P2 | | | todo | Owner | | | | It may run Xorg; the extension is only tested on Wayland |
| T-023 | Full-screen desktops on Linux Mint (Cinnamon) | feat | P3 | | | todo | AI | | | | The wizard shows it as unavailable there |
| T-024 | Try full-screen desktops and the wizard on the MacBook | test | P1 | | | owner-test | Owner | | | [PR #1](https://github.com/TLaw763/macOS-linux-fusion/pull/1) | [Checklist and pending decisions](tasks/T-024.md) |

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
| T-020 | Full-screen desktops | 2026-12-27 | PR #1 (423f12d) · [research](research/fullscreen.md) |
| T-021 | Setup wizard | 2026-12-27 | PR #1 (423f12d) |
| T-022 | ⌃⌘F should do what the maximise button does | 2026-12-27 | PR #1 (423f12d) |
