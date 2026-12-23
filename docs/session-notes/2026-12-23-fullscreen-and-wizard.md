# 2026-12-23: full-screen desktops and the setup wizard (MacBook)

Done next to the keyboard session, on its own branch and worktree. It doesn't touch the keyboard's files.

**Shipped**
- T-020 full-screen desktops (`src/fullscreen/`) and T-021 setup wizard (`setup.sh`, `src/wizard/`), in one PR.

**Verified**
- In hidden GNOME 46 desktops with a virtual mouse and keyboard: the button, the bar on demand, F11, dragging, new, closed and minimised windows, lock and unlock, Zorin's tiling and taskbar, two screens.
- Real Brave: keeps its tabs, fills the screen, goes back.
- The wizard, clicked through, with a stand-in for the keyboard installer: add, remove, password refused, uninstall.

**Not verified**
- Anything on the real desktop: it isn't installed there. Files, X11 apps, Xorg sessions, trackpad gestures, and how hard to push for the bar.
- The wizard with the real keyboard installer and the real password dialog.

**Owner decisions**
- None yet. D-020 to D-022 are proposals.
