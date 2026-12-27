# Architecture

## Overview

```
keyboards ─► keyd (root) ─► one virtual keyboard ─► desktop, login screen, consoles
               ▲ config + app context
        mlf-keyboardd (root, D-Bus + polkit)
               ▲ fixed choices only
   GNOME extension or Cinnamon applet · settings · mlf command
```

keyd grabs each keyboard below the desktop and re-emits translated keys. That is what makes this system-wide: it doesn't matter which app, toolkit or display server reads them.

## Components

| Part | Where | Job |
|---|---|---|
| Layout | `src/service/mlf_keymap.py` | Pure functions: settings in, keyd config out. All shortcuts live here |
| Service | `src/service/mlf_keyboardd.py` | Owns the state, writes `/etc/keyd/mlf-*.conf`, tells keyd which app context applies |
| Extension | `src/extension/` | Reports the focused app's context; system menu tile; settings window (`prefs.js`) |
| Cinnamon | `src/cinnamon/` | The same for Linux Mint: panel applet, and a page in System Settings |
| App list | `src/apps.json` | Which window classes are terminals, browsers and so on; shared by both desktops |
| CLI | `src/service/mlf` | `status`, `on`, `off`, `layout`, `settings`, `doctor` |
| Files | `src/nautilus/`, `src/nemo/` | Return renames |
| Installers | `install.sh` (root), `scripts/user_setup.py` (user) | Back up, install, restore. `user_setup.py` holds the desktop's side of the shortcuts, for every desktop it finds |

## How the layout works

- Command is a keyd layer that behaves as **Control**, so unlisted shortcuts and ⌘click work by themselves. Only exceptions are listed.
- ⌘Tab swaps to a **Super** layer while Command stays down, so the app switcher behaves as on macOS.
- An app context rebinds the modifier keys to another set of layers (`tcmd`, `topt`, `tctl` for terminals) or changes a few keys. Every change starts from `reset`, so contexts can't pile up.
- In terminals every letter is mapped to Ctrl+Shift+letter. An unlisted ⌘D must never reach the shell as Ctrl+D.
- Option is **AltGr**, so with the Macintosh variant of the input source it types special characters. It stays Alt in terminals and editors, and ⌥⌘ and ⌃⌥ with a letter are spelled out as Ctrl+Alt.
- What a chord does on the desktop is a setting there. The chords are ones neither desktop uses itself: screenshots go out as Super+Print because panels use Super+Shift+number.
- Option+arrow is sent as Ctrl+arrow (word movement), so GNOME's workspace shortcut had to move from Ctrl+arrow to Ctrl+Alt+arrow, which is what physical Ctrl+arrow now sends.
- A PC keyboard gets its own config where keyd *aliases* swap Alt and Super before anything else applies.

## Data

`/etc/macos-linux-fusion/keyboard.json` (settings), `/etc/keyd/mlf-*.conf` (generated), `~/.config/macos-linux-fusion/apps.json` (optional app overrides). Backups of what was replaced: `/var/lib/macos-linux-fusion/backup` and `~/.local/state/macos-linux-fusion/backup`.

## When something is down

- **Service down:** the config files stay, so keyd keeps the general layout, only without app contexts.
- **Extension or applet missing, or GNOME's screen locked:** context is `default`.
- **keyd down:** keyboards behave as plain keyboards. systemd restarts it.

## Security

keyd's socket is as good as root, so users don't need the `keyd` group for this. The service accepts only on/off, a layout from a fixed list for a known keyboard id, and a context from a fixed list. polkit allows that for the person at the screen; others need an administrator. The service runs in a systemd sandbox with no capabilities.

## Full-screen desktops

A separate GNOME extension, `src/fullscreen/`, with no service and no root part. It shares nothing with the keyboard, so either works, breaks and gets removed without the other.

| File | Job |
|---|---|
| `spaces.js` | Notices a window being maximised or full-screened, moves it to a workspace of its own and back |
| `bars.js` | Hides the top bar (or Zorin's taskbar) there, and slides it in when the pointer pushes against its edge |
| `extension.js` | Joins them, and drops the bar's reserved space on those workspaces only |

It replaces three of the shell's internal methods while it is on: `Workspace.set_builtin_struts`, `LayoutManager._updateActorVisibility` and `WorkspaceTracker._checkWorkspaces`, which would remove the empty desktop a full-screen app came from. It also takes over GNOME's `toggle-fullscreen` shortcut, which ⌃⌘F sends. Those can change between GNOME versions, so `metadata.json` lists only versions it was tested on. Locking the screen turns extensions off, so `spaces.js` remembers its windows until the unlock.

## Setup wizard

`setup.sh` copies the app to `~/.local/share/macos-linux-fusion/app` and opens `src/wizard/wizard.py`, the window. `src/wizard/features.py` does the work and also runs from a terminal. Each feature is a class with `status`, `unsupported`, `add` and `remove`; a feature that is just a GNOME extension needs about six lines.

The keyboard feature only calls `install.sh` and `install.sh --uninstall`, so the two can change separately. From the window, `sudo` is replaced by `pkexec` for that one call, which asks for the password in a dialog.
