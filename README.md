# macOS-linux-fusion

macOS behaviour on Zorin OS, starting with the keyboard: Command runs your shortcuts and Control takes a secondary role, on every keyboard, in every app, including the login screen and text consoles.

![The settings window](docs/media/settings.png)

## Install

For Zorin OS 18 (GNOME 46). Linux Mint isn't supported yet: the system half works there, the desktop half doesn't ([details](docs/research/linux-mint.md)). Run as your normal user; it asks for sudo.

```bash
bash install.sh
```

Log out and back in, then run `mlf doctor`. To remove it and restore the setup you had before: `bash install.sh --uninstall`.

**If the keyboard ever misbehaves:** hold Backspace + Escape + Enter to stop the remapping, or run `mlf off`.

## Use

Turn it on or off from the system menu (the **macOS Keys** tile), or open **macOS Keyboard** from the app list for the settings.

| Keys | Does |
|---|---|
| ⌘ + any letter | The app's own shortcut: ⌘C, ⌘V, ⌘S, ⌘F, ⌘W, ⌘Q… In terminals ⌘C copies and ⌃C still interrupts |
| ⌘click | Select several items |
| ⌘Tab, ⌘` | Switch apps, switch windows of one app |
| ⌘Space, ⌃↑ | Overview and search |
| ⌘← → ↑ ↓ | Start or end of line, top or bottom of document |
| ⌥← → , ⌥⌫ | Move or delete by word |
| ⌃← → | Previous or next workspace (with ⇧: take the window along) |
| ⌃A ⌃E ⌃K ⌃D… | macOS text editing keys, outside terminals and code editors |
| ⌘H, ⌘M | Minimise |
| ⇧⌘3, ⇧⌘4, ⇧⌘5 | Screenshot, or the screenshot tool |
| ⌃⌘Q, ⌃⌘F, ⌃⌘Space | Lock, full screen, emoji |
| ⌃⌘ + arrows | Tile the window |
| ⇧⌘[ , ⇧⌘] | Previous or next tab |
| In Files | ⌘↑ parent folder, ⌘↓ open, Return rename, ⌘⌫ trash, ⌘I properties, ⇧⌘. hidden files |

**Keyboards.** Any keyboard works as soon as it connects. Command is the ⌘ or Windows key, the same as when you plug a PC keyboard into a Mac. For a PC keyboard you can switch it to Alt, so Command sits next to the space bar, or leave a keyboard alone completely. The choice is remembered per model.

**Apps.** Terminals, browsers, Files and code editors get their own adjustments. Games, virtual machines and remote desktops get every key as printed. To correct one, put its window class and one of `default`, `terminal`, `browser`, `files`, `editor` or `passthrough` in `~/.config/macos-linux-fusion/apps.json`:

```json
{"my-terminal": "terminal"}
```

## Pick features with the wizard

![The wizard](docs/media/wizard.png)

```bash
bash setup.sh
```

Tick the macOS features you want, press Apply, and log out and back in. Open **macOS Features** from the app list to add or remove them later. `bash setup.sh --uninstall` removes all of them, and the app.

## Full-screen desktops

The maximise button gives a window its own desktop and the whole screen, like the green button on a Mac. Press it again to go back.

- **Top bar:** push the pointer against the top of the screen. It stays while you use it.
- **Just maximise:** hold Option while you press the button, or drop the window on the top edge.
- **F11 and videos** get their own desktop too.

It needs GNOME 46. On a second screen the button only maximises. [How it compares with macOS](docs/research/fullscreen.md).

## Known limits

- Terminals *inside* an editor (VS Code, T3 Code) look like the editor from outside: there, use the editor's own copy shortcut, because ⌘C arrives as Ctrl+C.
- ⌘H minimises, because GNOME can't hide an app.
- Option doesn't type special characters (⌥G for ©) yet.
- GNOME Settings doesn't accept outside panels, so the settings are their own window.

## Tests

```bash
gjs -m tests/test_contexts.js
KEYD_SRC=/path/to/keyd-2.5.0 python3 -B -m unittest discover tests
bash tests/shell/run.sh /tmp/shots
KERNEL=/path/to/vmlinuz bash tests/vm/run.sh
```

The second runs the layout on keyd's own engine. The third loads the extension in a hidden second desktop. The fourth runs the installer in a throwaway VM with fake Apple and PC keyboards.

For the full-screen desktops and the wizard:

```bash
python3 -B -m unittest tests/test_wizard.py
bash tests/fullscreen/run.sh /tmp/shots
bash tests/wizard/run.sh /tmp/shots
```

The last two run in hidden desktops of their own. Add scenario names after the folder to run only some, for example `bar taskbar`.

## About

A personal project, not affiliated with Apple, Zorin or GNOME. It installs a root service and remaps your keyboard, so read [docs/architecture.md](docs/architecture.md) first if you're unsure.

## Working on this project

[PROJECT_STATUS.md](PROJECT_STATUS.md) says where it stands, [docs/architecture.md](docs/architecture.md) how it works, and [docs/research/keyboard.md](docs/research/keyboard.md) why it's built this way. The repo uses the project kit: open a session here and say "pick up where we left off".
