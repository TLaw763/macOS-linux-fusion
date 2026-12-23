# macOS-linux-fusion

macOS behaviour on Zorin OS and Linux Mint, starting with the keyboard: Command runs your shortcuts and Control takes a secondary role, on every keyboard, in every app, including the login screen and text consoles.

![The settings window](docs/media/settings.png)

## Install

For Zorin OS 18 (GNOME 46) and Linux Mint 27 (Cinnamon 6.8). Run as your normal user; it asks for sudo.

```bash
bash install.sh
```

Log out and back in, then run `mlf doctor`. Run the same command again to update. To remove it and restore the setup you had before: `bash install.sh --uninstall`.

**If the keyboard ever misbehaves:** hold Backspace + Escape + Enter to stop the remapping, or run `mlf off`.

## Use

Turn it on or off from the system menu (the **macOS Keys** tile), or open **macOS Keyboard** from the app list for the settings. On Linux Mint the switch is in the panel, and the settings are a page in System Settings, under Hardware.

![Linux Mint](docs/media/linux-mint.png)

| Keys | Does |
|---|---|
| ⌘ + any letter | The app's own shortcut: ⌘C, ⌘V, ⌘S, ⌘F, ⌘W, ⌘Q… In terminals ⌘C copies and ⌃C still interrupts |
| ⌘click | Select several items |
| ⌘Tab, ⌘` | Switch apps (windows on Mint), switch windows of one app |
| ⌘Space | Search: the overview, or the menu on Mint |
| ⌃↑ or F3, ⌃↓, F4 | All windows, workspaces, apps |
| ⌘F3 | Show the desktop |
| ⌘← → ↑ ↓ | Start or end of line, top or bottom of document |
| ⌥← → , ⌥⌫, ⌥↑ ↓ | Move or delete by word, move by paragraph |
| ⌥ + letter | Special characters: ⌥G ©, ⌥E then E é, ⌥- – (US layout, outside terminals and editors) |
| ⌃← → | Previous or next workspace (with ⇧: take the window along) |
| ⌃A ⌃E ⌃K ⌃D… | macOS text editing keys, outside terminals and code editors |
| ⌘H, ⌘M | Minimise |
| ⇧⌘3, ⇧⌘4, ⇧⌘5 | Screenshot, or the screenshot tool (with ⌃ to the clipboard on Mint; GNOME always copies) |
| ⌥⌘Esc | System Monitor, to force quit |
| ⌘. | Escape; interrupts in terminals |
| ⌃⌘Q, ⌃⌘F, ⌃⌘Space | Lock, full screen, emoji |
| ⌃⌘ + arrows | Tile the window |
| ⇧⌘[ , ⇧⌘] | Previous or next tab |
| In Files | ⌘↑ parent folder, ⌘↓ open, Return rename, ⌘D duplicate, ⌘Y preview, ⌘⌫ trash, ⌘I properties, ⇧⌘. hidden files |

What differs from a Mac, and why: [the comparison](docs/research/macos-comparison.md).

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

The maximise button creates a new desktop, moves the app there and fills the screen, like the green button on a Mac. Press it again to go back. Do it with several apps and each has its own desktop, in the order you opened them: ⌃← and ⌃→ move between them.

- **Top bar:** push the pointer against the top of the screen. It stays while you use it.
- **Keyboard:** ⌃⌘F does the same as the button.
- **Your first desktop** stays where it is, even when it's empty. Newly opened apps go there. An app that was full screen when you closed it opens full screen again.
- **Just maximise:** hold Option while you press the button, or drop the window on the top edge.
- **Videos** get their own desktop while they play full screen. The F11 key still belongs to the app.

It needs GNOME 46. On a second screen the button only maximises. [How it compares with macOS](docs/research/fullscreen.md).

## Known limits

- Terminals *inside* an editor (VS Code, T3 Code) look like the editor from outside: there, use the editor's own copy shortcut, because ⌘C arrives as Ctrl+C.
- ⌘H minimises, because Linux desktops can't hide an app.
- Shortcuts with the Fn/Globe key don't work, except Fn with arrows, delete and the F keys.
- Mint 22 and Cinnamon on Wayland haven't been tried ([details](docs/research/linux-mint.md)).
- GNOME Settings doesn't accept outside panels, so the settings are their own window.

## Tests

`tests/setup.sh` fetches what the tests need (compiler, QEMU, keyd's source, Mint's packages) into `~/.cache/macos-linux-fusion`, without installing anything.

```bash
bash tests/setup.sh
C=~/.cache/macos-linux-fusion
export KEYD_SRC=$C/keyd-2.5.0 CC=$C/tools/cc QEMU=$C/tools/qemu KERNEL=$(ls $C/tools/boot/vmlinuz-*)
gjs -m tests/test_contexts.js
python3 -B -m unittest discover tests                             # the layout, on keyd's own engine
bash tests/shell/run.sh /tmp/shots                                # a hidden GNOME desktop
MLF_PART=keys bash tests/shell/run.sh                             # the same, pressing the shortcuts
EVDEV=$C/tools/usr/lib/python3/dist-packages bash tests/vm/run.sh # installer and service, in a VM copy of this machine
BASE=$C/mint bash tests/vm/run.sh guest                           # the same on Linux Mint
BASE=$C/mint bash tests/vm/run.sh cinnamon-desktop /tmp/shots     # a real Cinnamon session
BASE=$C/mint bash tests/vm/run.sh cinnamon-apps /tmp/shots
```

For the full-screen desktops and the wizard:

```bash
python3 -B -m unittest tests/test_wizard.py
bash tests/fullscreen/run.sh /tmp/shots
bash tests/wizard/run.sh /tmp/shots
```

The last two run in hidden desktops of their own. Add scenario names after the folder to run only some, for example `bar taskbar`.

## About

A personal project, not affiliated with Apple, Zorin, GNOME or Linux Mint. [MIT licence](LICENSE). It installs a root service and remaps your keyboard, so read [docs/architecture.md](docs/architecture.md) first if you're unsure.

## Working on this project

[PROJECT_STATUS.md](PROJECT_STATUS.md) says where it stands, [docs/architecture.md](docs/architecture.md) how it works, and [docs/research/keyboard.md](docs/research/keyboard.md) why it's built this way. The repo uses the project kit: open a session here and say "pick up where we left off".
