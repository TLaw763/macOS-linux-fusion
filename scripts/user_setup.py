#!/usr/bin/python3 -I
"""The per-user half of the installation. Runs as the desktop user, never as root.

  user_setup.py install <repo>    back up, then apply shortcuts and the extension
  user_setup.py uninstall         put everything back as it was
"""
import json
import os
import pathlib
import shutil
import sys

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib  # noqa: E402

UUID = "macos-linux-fusion@tlaw763"
DATA = pathlib.Path(GLib.get_user_data_dir())
CONFIG = pathlib.Path(GLib.get_user_config_dir())
BACKUP = pathlib.Path(GLib.get_user_state_dir()) / "macos-linux-fusion" / "backup"
EXTENSION = DATA / "gnome-shell/extensions" / UUID
NAUTILUS = DATA / "nautilus-python/extensions/macos-files-shortcuts.py"
# The older setup force-writes its own shortcuts at every login, undoing these.
OLD_AUTOSTART = CONFIG / "autostart/gnome-keybindings-restore.desktop"

WM = "org.gnome.desktop.wm.keybindings"
SHELL = "org.gnome.shell.keybindings"
SHORTCUTS = {
    # Ctrl+arrows move between workspaces, but arrive as Ctrl+Alt+arrows so that
    # Option+arrows (sent as Ctrl+arrows) can still move by word inside apps.
    (WM, "switch-to-workspace-left"): ["<Control><Alt>Left"],
    (WM, "switch-to-workspace-right"): ["<Control><Alt>Right"],
    (WM, "move-to-workspace-left"): ["<Control><Shift><Alt>Left"],
    (WM, "move-to-workspace-right"): ["<Control><Shift><Alt>Right"],
    (WM, "switch-applications"): ["<Super>Tab"],
    (WM, "switch-group"): ["<Super>Above_Tab"],
    (WM, "minimize"): ["<Super>h"],
    (SHELL, "screenshot"): ["<Super><Shift>3"],
    (SHELL, "show-screenshot-ui"): ["<Super><Shift>4", "<Super><Shift>5"],
}


def read_state():
    try:
        return json.loads((BACKUP / "settings.json").read_text())
    except FileNotFoundError:
        return None


def set_extensions(change):
    shell = Gio.Settings.new("org.gnome.shell")
    shell.set_strv("enabled-extensions", change(shell.get_strv("enabled-extensions")))


def install(repo):
    if read_state() is None:        # keep the first backup if installed again
        BACKUP.mkdir(parents=True, exist_ok=True)
        saved = {}
        for schema, key in SHORTCUTS:
            value = Gio.Settings.new(schema).get_user_value(key)
            saved[f"{schema} {key}"] = value.unpack() if value else None
        had_keyd = "keyd" in Gio.Settings.new("org.gnome.shell").get_strv("enabled-extensions")
        for path in (OLD_AUTOSTART, NAUTILUS):
            if path.exists():
                shutil.copy2(path, BACKUP / path.name)
        (BACKUP / "settings.json").write_text(json.dumps({"shortcuts": saved, "keyd_extension": had_keyd}, indent=2))
    OLD_AUTOSTART.unlink(missing_ok=True)

    for (schema, key), value in SHORTCUTS.items():
        Gio.Settings.new(schema).set_strv(key, value)

    shutil.copytree(repo / "src/extension", EXTENSION, dirs_exist_ok=True)
    NAUTILUS.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(repo / "src/nautilus" / NAUTILUS.name, NAUTILUS)
    # keyd's own extension resets app shortcuts on every focus change: replace it.
    set_extensions(lambda on: [*(e for e in on if e not in ("keyd", UUID)), UUID])
    Gio.Settings.sync()
    print(f"User settings applied. Backup: {BACKUP}")


def uninstall():
    state = read_state()
    if state is None:
        sys.exit("Nothing to undo for this user.")
    for name, value in state["shortcuts"].items():
        schema, key = name.split()
        settings = Gio.Settings.new(schema)
        settings.reset(key) if value is None else settings.set_strv(key, value)
    back = ["keyd"] if state["keyd_extension"] else []
    set_extensions(lambda on: [*(e for e in on if e not in (UUID, *back)), *back])
    Gio.Settings.sync()
    shutil.rmtree(EXTENSION, ignore_errors=True)
    for path in (OLD_AUTOSTART, NAUTILUS):
        saved = BACKUP / path.name
        if saved.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(saved, path)
        else:
            path.unlink(missing_ok=True)
    shutil.rmtree(BACKUP)
    print("User settings restored.")


if __name__ == "__main__":
    if os.geteuid() == 0:
        sys.exit("Run this as your normal user, not root.")
    match sys.argv[1:]:
        case ["install", repo]:
            install(pathlib.Path(repo))
        case ["uninstall"]:
            uninstall()
        case _:
            sys.exit(__doc__.strip())
