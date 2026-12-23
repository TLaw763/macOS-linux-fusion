# Project status

> One screen. The assistant updates it whenever the state changes. Details live in the linked files.

**Last updated:** 2026-12-24

| | |
|---|---|
| **Project** | macOS behaviour on Zorin OS and Linux Mint, starting with a system-wide macOS keyboard mode |
| **Status** | First version on the MacBook since 2026-12-23. Mint support and the macOS comparison are done and in review |
| **Phase** | Phase 1: Keyboard ([roadmap](docs/roadmap.md)) |
| **Stack** | keyd, Python (system service), GJS (GNOME 46 extension, Cinnamon applet), Bash |
| **Runs on / hosting** | Zorin OS 18.2, Linux Mint 27; nothing hosted |
| **Repo** | [TLaw763/macOS-linux-fusion](https://github.com/TLaw763/macOS-linux-fusion) (public) |

## In flight
- PR #2 · Linux Mint, MIT licence, macOS comparison
- T-001 · Try it on the MacBook

## Next up (top 3; full list in [tracker](docs/tracker.md))
1. T-001 · Try it
2. T-002 · CI
3. T-012 · Try it on a real Mint machine

## Waiting on the owner
- Merge PR #2
- `bash install.sh` on the MacBook, log out and in, then the T-001 list
- Confirm D-001 to D-004 and D-012 after trying it

## Known risks
- The mode depends on keyd. If it misbehaves: Backspace + Escape + Enter, or `mlf off`.
- The older setup's keyboard installers would bring the old config back.
