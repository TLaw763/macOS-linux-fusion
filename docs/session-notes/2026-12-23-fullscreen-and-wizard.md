# 2026-12-23: full-screen desktops and the setup wizard (MacBook)

Done next to the keyboard session, on its own branch and worktree. It doesn't touch the keyboard's files.

**Shipped**
- T-020 full-screen desktops (`src/fullscreen/`) and T-021 setup wizard (`setup.sh`, `src/wizard/`), in one PR.

**Verified**
- In hidden GNOME 46 desktops with a virtual mouse and keyboard: the button, the bar on demand, F11, dragging, new, closed and minimised windows, lock and unlock, Zorin's tiling and taskbar, two screens.
- Real Brave and Files: keep their toolbars, fill the screen, go back.
- The wizard, clicked through, with a stand-in for the keyboard installer: add, remove, password refused, uninstall.

**Not verified**
- Anything on the real desktop: it isn't installed there. X11 apps, Xorg sessions, trackpad gestures, and how hard to push for the bar.
- The wizard with the real keyboard installer and the real password dialog.

**Owner decisions**
- 2026-12-24, D-020: every app gets a new desktop, also when it was alone on its own, and nothing uses the F11 kind. D-021 and D-022 are still proposals.

**2026-12-24**
- ⌃⌘F does what the button does (T-022). The first desktop stays when it's empty. Apps that open maximised get their own desktop.
- Fixed: the pointer stuck to the top edge if it was there when full screen started.
