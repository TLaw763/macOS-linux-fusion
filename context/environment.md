# Environment (machine facts)

Facts the assistant needs to build, test and run things on each machine. **No secrets.** No passwords, keys, tokens or serial numbers. Note *where* a secret lives (for example "API key is in `.env.local`, copied by the owner"), never its value.

The assistant fills this in during the bootstrap session with read-only version checks, and updates it whenever something changes.

---

## Machine: MacBook Pro 11,5

| Item | Value | Checked |
|---|---|---|
| OS and version | Zorin OS 18.2, GNOME Shell 46.0 on Wayland, kernel 7.0.0-56 | 2026-12-23 |
| keyd | 2.5.0 from `ppa:keyd-team/ppa`; the binary is `keyd.rvaiya` | 2026-12-23 |
| Internal keyboard | `05ac:0274`, shared with the trackpad; `hid_apple` fnmode 3, no swaps | 2026-12-23 |
| Languages | Python 3.12.3, GJS 1.80.2 | 2026-12-23 |
| Not installed | C compiler, QEMU, shellcheck. `tests/setup.sh` unpacks copies into `~/.cache/macos-linux-fusion` (about 2 GB) | 2026-12-23 |

Known keyboards: Magic Keyboard `004c:0267`, X85 `0c45:fefe` and `0c45:8006`, 2.4G dongle `05ac:024f`, UGREEN `2b89:6209`.

## Test images

`tests/vm/run.sh` can run another release with `BASE` (`tests/setup.sh mint` prepares Linux Mint 27).

## Commands

| What | Command | Notes |
|---|---|---|
| Install | `bash install.sh` | Asks for sudo: the owner runs it (R-004) |
| Test | see [README](../README.md#tests) | About a minute when run side by side |
| Context check | `bash scripts/check-context.sh` | |
