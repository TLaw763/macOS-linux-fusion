# Decision register

One row per decision. This is the project's memory of *why*. Read it at the start of every session; check it before suggesting anything that might contradict a past choice.

## How to use

- **Status:** `Open` (needs deciding) · `Proposed` (assistant's recommendation, not yet accepted) · `Accepted` · `Deferred` (on purpose, with a revisit trigger) · `Superseded by D-NNN` · `Amended` (keep the old text and add the amendment with its date).
- **Proposed is not permission.** Don't build on a decision until it's `Accepted`.
- **Owner's words:** record a short quote of what the owner said when deciding, with the date.
- **Consequences:** what the choice results in. What it enables, what it rules out, its cost to reverse, and which phases or files it affects.
- **Revisit when:** the concrete trigger that should reopen it (for example "a second user signs up", "the free tier runs out").
- Big or hard-to-reverse decisions also get an ADR in `adrs/`; link it in the last column.
- Never delete a row. Supersede or amend it.

## Register

| ID | Decision | Status | Chosen option | Owner's words (date) | Consequences | Revisit when | ADR / link |
|---|---|---|---|---|---|---|---|
| D-001 | Which level of the system | Proposed | keyd, driven by our own small service; no kernel changes | "Do as much research as possible, in to what ever level of access you need" (2026-12-23) | Works for all keyboards and apps; depends on the keyd package from its PPA | keyd stops being maintained, or a needed key can't be reached | [research](research/keyboard.md) |
| D-002 | Default for unknown keyboards | Proposed | ⌘ or Windows key is Command, as macOS does; PC layout is a per-keyboard setting | "connecting external keyboards function the same in the macos mode" (2026-12-23) | The owner's current keyboards keep working as they do now | Most keyboards need changing by hand | [research](research/keyboard.md) |
| D-003 | Where the settings live | Proposed | System menu tile and own settings window | "also explore adding it to the settings" (2026-12-23) | Survives Zorin updates; not a page inside GNOME Settings | GNOME accepts outside panels | [research](research/keyboard.md) |
| D-004 | Control+letter text editing keys | Proposed | On by default, with a switch; off in terminals and editors | "the ctl key delegated to a more secondary role" (2026-12-23) | ⌃F, ⌃P and others no longer trigger Linux shortcuts in ordinary apps | The owner misses them | |
| D-008 | Visibility | Accepted | Public GitHub repo | "Can you make a public repo for this" (2026-12-23) | Nothing private may be committed: no hostnames, addresses, or names of private projects | | |
| D-010 | Licence | Open | Suggested: MIT, as on the owner's other public project | | Without a licence nobody else may legally use or change it | | [starter](process/starter-decisions.md#d-008) |
| D-020 | What the maximise button does | Proposed | The window stays maximised, on its own workspace without the top bar; not real full screen | "make the apps full screen button create a full screen desktop app like on macos" (2026-12-23) | Apps keep tabs, toolbars and buttons. Relies on two GNOME internals, so each GNOME version needs testing | An app looks wrong this way, or a new GNOME version | [research](research/fullscreen.md) |
| D-021 | One extension or two | Proposed | A separate extension for each feature | "make sure you can do it in parrelle to the keyboard work" (2026-12-23) | Features are picked, broken and removed separately; two entries in the Extensions app | Features need to share code | [architecture](architecture.md) |
| D-022 | How the wizard installs the keyboard | Proposed | Through `install.sh`'s public commands only | "pick which macos features they would like to add" (2026-12-23) | The wizard didn't have to wait for the keyboard work; `bash install.sh` keeps working alone | `install.sh` gets its own way to ask in a window | |
