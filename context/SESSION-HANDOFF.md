# Session handoff

**Last updated:** 2026-12-27

## First thing next session

Say "pick up" (Claude Code `/pickup`). Run `bash scripts/next-task.sh` and read the selected task's note if it has one.

## Where the project stands

- Keyboard mode uses keyd and a Python service. GNOME and Cinnamon share the layout. [PR #2](https://github.com/TLaw763/macOS-linux-fusion/pull/2) added Linux Mint support on 2026-12-24. The MacBook has that keyboard build. The [Phase 1 gate](../docs/roadmap.md) still needs real use.
- [PR #1](https://github.com/TLaw763/macOS-linux-fusion/pull/1) merged on 2026-12-27 (`423f12d`). The wizard lets users choose features. On GNOME 46, maximise and ⌃⌘F give an app its own desktop and keep its toolbars visible (D-020).
- The [test guide](../README.md#tests) covers isolated desktops and VMs. The owner runs commands that require sudo (R-004). The older keyboard installers can overwrite this setup.

## Archive

- [Handoff through 2026-12-24](../docs/archive/2026-12-24-handoff.md)
- [Full-screen desktops and wizard tests](../docs/session-notes/2026-12-23-fullscreen-and-wizard.md)
