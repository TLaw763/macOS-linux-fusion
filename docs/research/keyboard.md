# Research: where to put the macOS keyboard (2026-12-23)

Question: which level of the system can make Command the main shortcut key, for every keyboard, on Zorin OS 18.2 (GNOME 46, Wayland, kernel 7.0)?

| Level | Can it do this? | Verdict |
|---|---|---|
| **Kernel driver** (`hid_apple`, `swap_ctrl_cmd=1`) | Only Apple-driven keyboards. A plain swap: ⌘Tab becomes Ctrl+Tab, and ⌘C in a terminal interrupts | Not enough. Keep the swaps at 0. `fnmode=3` (the default) already gives media keys first on Apple keyboards |
| **udev hwdb** | Any keyboard, but only one key for another | Not enough |
| **XKB options** (`ctrl:swap_lwin_lctl`) | Per session; swaps keys, no per-app rules, not in consoles | Not enough |
| **keyd** | All keyboards, hotplug, layers, consoles, login screen; small C daemon, already in use here | **Chosen** |
| **Toshy / xwaykeyz, xremap** | Similar reach, large ready-made per-app list; user-level Python (Toshy), needs a third-party GNOME extension on Wayland, no per-keyboard settings window | Good fallback; a useful source of app shortcuts |
| **Own kernel module** | Yes, but must be rebuilt for every kernel, and a bug takes the machine down | No benefit over keyd |

## Facts the design rests on

Checked in source, not just docs: keyd 2.5.0 (installed), `hid-apple.c` at v7.0.

- `keyd bind` changes every loaded config, and `bind reset` returns to the file. Contexts need no reload.
- An explicit id beats the wildcard, and `k:` matches keyboards only. The MacBook trackpad shares `05ac:0274` with the keyboard, so this matters.
- keyd allows 32 layers per config. We use about 21 with the built-in ones.
- keyd drops key codes above 255, so the Fn/Globe key never reaches the desktop. Fn+arrows and the media keys work, because the kernel driver translates them first.
- A 2.4G dongle here reports Apple's own id (`05ac:024f`). An Apple id doesn't prove an Apple layout, so layout is a per-keyboard setting, not a guess.
- GNOME Settings has refused outside panels since 2011. Patching the `gnome-control-center` package would have to be redone at every Zorin update, which would hold back security fixes.
- On Wayland only a GNOME extension can tell which window is focused.

## Sources

- [keyd](https://github.com/rvaiya/keyd) and its [macOS example](https://sources.debian.org/src/keyd/2.5.0-5/examples/macos.conf)
- [hid-apple.c](https://github.com/torvalds/linux/blob/v7.0/drivers/hid/hid-apple.c)
- [Toshy](https://github.com/RedBearAK/toshy), [xwaykeyz](https://github.com/RedBearAK/xwaykeyz), [xremap](https://github.com/xremap/xremap)
- [GNOME on external Settings panels](https://discourse.gnome.org/t/gnome-control-center-plug-ins/2904)
- The owner's earlier keyd setup (private)
