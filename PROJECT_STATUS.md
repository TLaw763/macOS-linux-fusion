# Project status

> One screen. The assistant updates it whenever the state changes. Details live in the linked files.

**Last updated:** 2026-12-23

| | |
|---|---|
| **Project** | macOS behaviour on Zorin OS, starting with a system-wide macOS keyboard mode |
| **Status** | Keyboard mode installed on the MacBook 2026-12-23; first real use pending |
| **Phase** | Phase 1: Keyboard ([roadmap](docs/roadmap.md)) |
| **Stack** | keyd, Python (system service), GJS (GNOME 46 extension), Bash |
| **Runs on / hosting** | Zorin OS 18.2; nothing hosted |
| **Repo** | [TLaw763/macOS-linux-fusion](https://github.com/TLaw763/macOS-linux-fusion) (public) |

## In flight
- T-001 · Try it on the MacBook

## Next up (top 3; full list in [tracker](docs/tracker.md))
1. T-001 · Try it
2. T-011 · Linux Mint support
3. T-002 · CI

## Waiting on the owner
- Log out and in, then go through the T-001 list
- Choose a licence (D-010)
- Confirm D-001 to D-004 after trying it

## Known risks
- The mode depends on keyd. If it misbehaves: Backspace + Escape + Enter, or `mlf off`.
- The older setup's keyboard installers would bring the old config back.
