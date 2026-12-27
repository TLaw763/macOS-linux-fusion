# Project status

> One screen. The assistant updates it whenever the state changes. Details live in the linked files.

**Last updated:** 2026-12-27

| | |
|---|---|
| **Project** | macOS behaviour on Zorin OS and Linux Mint, starting with a system-wide macOS keyboard mode |
| **Status** | Keyboard mode installed on the MacBook on 2026-12-24. Full-screen desktops and the setup wizard merged on 2026-12-27. |
| **Phase** | Phase 1: Keyboard ([roadmap](docs/roadmap.md)) |
| **Stack** | keyd, Python (system service), GJS (GNOME 46 extension, Cinnamon applet), Bash |
| **Runs on / hosting** | Zorin OS 18.2, Linux Mint 27; nothing hosted |
| **Repo** | [TLaw763/macOS-linux-fusion](https://github.com/TLaw763/macOS-linux-fusion) (public) |

## In flight
- T-001 · [MacBook keyboard checks](docs/tasks/T-001.md)
- T-024 · [Full-screen and wizard checks](docs/tasks/T-024.md)

## Next up ([tracker](docs/tracker.md))
1. T-002 · Run unit tests in CI
2. T-023 · Full-screen desktops on Linux Mint (Cinnamon)

## Waiting on the owner
- T-001 · Log out and back in, run the keyboard checklist and confirm D-001 to D-004 and D-012.
- T-024 · Check PR #1 on the MacBook and confirm D-021 and D-022.

## Known risks
- The mode depends on keyd. If it misbehaves: Backspace + Escape + Enter, or `mlf off`.
- The older setup's keyboard installers would bring the old config back.
