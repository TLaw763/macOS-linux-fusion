# Gotchas

Traps hit once, written down so they aren't hit twice: build quirks, API surprises, tool behaviour, things that look right but aren't. The assistant adds an entry whenever something cost more than about 15 minutes, or would have caused a wrong "it works" claim.

Format: **symptom** → cause → fix or how to avoid. Add the date and versions where relevant.

---

- _none yet_

- **C code using keyd's source crashes for no reason** (2026-12-23, keyd 2.5.0) → `-I keyd/src` makes `<string.h>` find keyd's own `string.h`, so libc functions lose their prototypes → use `-iquote`.
- **Old shortcuts come back at every login or keyd start** (2026-12-23) → the owner's older keyboard setup installs `gnome-keybindings-restore.desktop` (runs `restore --force`) and a keyd drop-in that copies the old config back → our installer sets both aside; don't run its keyboard installers again.
- **App-specific shortcuts vanish after a focus change** (2026-12-23) → keyd's own GNOME extension runs `bind reset` each time → keep the `keyd` extension disabled. `mlf doctor` checks this.
- **A GNOME extension won't load, "missing description"** (2026-12-23, GNOME 46) → an empty string in `metadata.json` counts as missing.
- **Files vanish from `/tmp` in the test VM** (2026-12-23) → systemd empties `/tmp` at boot → copy what the guest needs elsewhere first.

- **The VM test fails with "previous setup is not back"** (2026-12-23) → the VM mirrors this machine, and the mode was already installed on it → `guest.py` now removes an existing install from the copy first.
- **The keyd PPA has nothing for Ubuntu 26.04** (2026-12-23) → Ubuntu carries keyd 2.5.0 itself from 26.04 → `install.sh` uses the archive first, the PPA only if needed.

- **A window in a hidden test desktop freezes or opens after 20 seconds** (2026-12-23) → GTK waits for the portal, the accessibility bus or the next drawn frame → `GDK_DEBUG=no-portals GTK_A11Y=none GSK_RENDERER=cairo`.
- **"Unable to find default local file monitor type" in tests** (2026-12-23) → 128 file watchers per user, shared with the real desktop; each full Zorin session takes dozens → run at most three hidden desktops, with `GNOME_SHELL_SESSION_MODE=user`.
- **A style set on a shell actor is ignored** (2026-12-23, GNOME 46) → St stops at an inline style that starts with `;`.
- **`record is undefined` or `too much recursion` in the shell log** (2026-12-23) → GNOME's workspace animation and Zorin's tiling extension do this by themselves; reproduced without our extensions.
- **Super+Shift+3 does nothing, or opens an app** (2026-12-23, Cinnamon 6.8, Zorin taskbar) → panels bind Super+number, Super+Shift+number, and on Cinnamon Super+` too → send chords no panel uses, and check them in the real desktop, because the schemas don't list applet shortcuts.
- **Apps started by a shortcut crash in the Cinnamon VM test, "Loader process exited early"** (2026-12-23) → pam_systemd gives the session CAP_WAKE_ALARM, and the icon loader's sandbox (bwrap) refuses any capability → the test drops it with `setpriv`.
- **A second Command shortcut deletes more than expected** (2026-12-23) → with Shift held, an unlisted key falls through to the Command layer, so `cmd.backspace = delete` also makes Shift+Delete → list the Shift version whenever a binding deletes something.

<!-- Example:
- **Tests pass locally but fail in CI with a timezone mismatch** (2026-11-20, Node 24) → the local machine runs SAST, CI runs UTC → set `TZ=UTC` in the test script so both agree.
-->
