#!/usr/bin/python3 -I
"""The per-user half of the installation. Runs as the desktop user, never as root.

  user_setup.py install <repo>    back up, then apply shortcuts and the extension or applet
  user_setup.py uninstall         put everything back as it was

Every supported desktop on the machine is set up, so it doesn't matter which one is running.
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
APPLET = DATA / "cinnamon/applets" / UUID
NAUTILUS = DATA / "nautilus-python/extensions/macos-files-shortcuts.py"
NEMO = DATA / "nemo-python/extensions/macos_files_shortcuts.py"
# The older setup force-writes its own shortcuts at every login, undoing these.
OLD_AUTOSTART = CONFIG / "autostart/gnome-keybindings-restore.desktop"

# The desktop's side of the shortcuts that mlf_keymap.py sends. Ctrl+arrows move between
# workspaces, but arrive as Ctrl+Alt+arrows so that Option+arrows (sent as Ctrl+arrows)
# can still move by word inside apps. A list ending in ... is added to what is there.
WINDOWS = {
    "switch-to-workspace-left": ["<Control><Alt>Left"],
    "switch-to-workspace-right": ["<Control><Alt>Right"],
    "move-to-workspace-left": ["<Control><Shift><Alt>Left"],
    "move-to-workspace-right": ["<Control><Shift><Alt>Right"],
    "minimize": ["<Super>h"],
    "toggle-fullscreen": ["<Super>F11", ...],
    "show-desktop": ["<Super>d", ...],
    "switch-input-source": ["<Super>space", ...],
}
GNOME = {
    "org.gnome.desktop.wm.keybindings": {
        **WINDOWS,
        "switch-applications": ["<Super>Tab"],
        "switch-group": ["<Alt>Above_Tab", "<Super>Above_Tab"],
    },
    "org.gnome.shell.keybindings": {
        "screenshot": ["<Super>Print", "<Control><Super>Print", ...],
        "show-screenshot-ui": ["<Super><Shift>Print", "<Control><Super><Shift>Print", ...],
        "toggle-overview": ["<Super>F3", "<Super><Shift>F3", ...],
        "toggle-application-view": ["<Super>a", ...],
    },
    "org.gnome.settings-daemon.plugins.media-keys": {
        "home": ["<Super>e", ...],
        "screensaver": ["<Super>l", ...],
    },
}
CINNAMON = {
    "org.cinnamon.desktop.keybindings.wm": {
        **WINDOWS,
        "switch-windows": ["<Super>Tab"],
        "switch-windows-backward": ["<Shift><Super>Tab"],
        "toggle-window-selection": ["<Super>F3", ...],
        "toggle-workspace-selection": ["<Super><Shift>F3", ...],
    },
    "org.cinnamon.desktop.keybindings.media-keys": {
        "screenshot": ["<Super>Print", ...],
        "area-screenshot": ["<Super><Shift>Print", ...],
        "screenshot-clip": ["<Control><Super>Print", ...],
        "area-screenshot-clip": ["<Control><Super><Shift>Print", ...],
        "home": ["<Super>e", ...],
        "screensaver": ["<Super>l", ...],
    },
    "org.cinnamon.desktop.keybindings": {"looking-glass-keybinding": []},     # was Super+L
}
TERMINAL = {
    "org.gnome.Terminal.Legacy.Keybindings:/org/gnome/terminal/legacy/keybindings/": {
        "select-all": "<Control><Shift>a",
    },
}
# A custom shortcut: neither desktop has a force quit window, this is the closest.
FORCE_QUIT = {"name": "Force quit", "command": "gnome-system-monitor", "binding": "<Control><Shift>Escape"}
MEDIA_KEYS = "org.gnome.settings-daemon.plugins.media-keys"
GNOME_CUSTOM = f"/{MEDIA_KEYS.replace('.', '/')}/custom-keybindings/mlf-force-quit/"
CINNAMON_KEYS = "org.cinnamon.desktop.keybindings"
CINNAMON_CUSTOM = "custom-mlf-force-quit"       # Cinnamon wants "custom" in the name


def available(schema):
    """The schema if it is installed, else None. Asking Gio.Settings for a missing one aborts."""
    return Gio.SettingsSchemaSource.get_default().lookup(schema.partition(":")[0], True)


def open_settings(schema):
    name, _, path = schema.partition(":")
    return Gio.Settings.new_with_path(name, path) if path else Gio.Settings.new(name)


def set_value(settings, key, value):
    """Set a key of any type to a value that may have been through JSON."""
    kind = settings.get_value(key).get_type_string()
    if kind == "a(ss)":
        value = [tuple(v) for v in value]       # JSON has no tuples
    settings.set_value(key, GLib.Variant(kind, value))


def set_list(schema, key, change):
    settings = open_settings(schema)
    settings.set_strv(key, change(settings.get_strv(key)))


def with_mac_symbols(schema):
    """The input sources with US English replaced by its Macintosh variant, where Option
    types special characters. Other languages are the user's choice, in the same setting."""
    sources = open_settings(schema).get_value("sources").unpack()
    if not sources:                             # nothing chosen: the system's layout is used
        try:
            system = pathlib.Path("/etc/default/keyboard").read_text()
        except FileNotFoundError:
            return []
        if 'XKBLAYOUT="us"' in system and 'XKBVARIANT=""' in system:
            sources = [("xkb", "us")]
    return [("xkb", "us+mac") if tuple(s) == ("xkb", "us") else tuple(s) for s in sources]


def wanted_settings():
    """{(schema, key): value} for the desktops and apps on this machine."""
    wanted = {}
    tables = []
    for shell, table, sources in (("org.gnome.shell", GNOME, "org.gnome.desktop.input-sources"),
                                  ("org.cinnamon", CINNAMON, "org.cinnamon.desktop.input-sources")):
        if available(shell):
            tables += [table, {sources: {"sources": with_mac_symbols(sources)}}]
    if not tables:
        sys.exit("This needs GNOME (Zorin OS, Ubuntu) or Cinnamon (Linux Mint).")
    for table in (*tables, TERMINAL):
        for schema, keys in table.items():
            found = available(schema)
            for key, value in keys.items():
                if not found or not found.has_key(key):     # older releases lack a few
                    continue
                if value and value[-1] is ...:
                    ours = value[:-1]
                    value = ours + [v for v in open_settings(schema).get_strv(key) if v and v not in ours]
                wanted[schema, key] = value
    return wanted


def read_state():
    try:
        return json.loads((BACKUP / "settings.json").read_text())
    except FileNotFoundError:
        return None


def copy_desktop_part(source, target, repo):
    shutil.copytree(source, target, dirs_exist_ok=True)
    shutil.copy(repo / "src/apps.json", target)


def install(repo):
    wanted = wanted_settings()
    gnome, cinnamon = available("org.gnome.shell"), available("org.cinnamon")

    state = read_state()
    if state is None:
        BACKUP.mkdir(parents=True, exist_ok=True)
        state = {"shortcuts": {}, "keyd_extension": bool(gnome) and
                 "keyd" in open_settings("org.gnome.shell").get_strv("enabled-extensions")}
        for path in (OLD_AUTOSTART, NAUTILUS, NEMO):
            if path.exists():
                shutil.copy2(path, BACKUP / path.name)
    # Installing again keeps the first backup, and adds whatever this version newly changes.
    for schema, key in wanted:
        if f"{schema} {key}" not in state["shortcuts"]:
            value = open_settings(schema).get_user_value(key)
            state["shortcuts"][f"{schema} {key}"] = value.unpack() if value else None
    (BACKUP / "settings.json").write_text(json.dumps(state, indent=2))
    OLD_AUTOSTART.unlink(missing_ok=True)

    for (schema, key), value in wanted.items():
        set_value(open_settings(schema), key, value)

    if gnome:
        copy_desktop_part(repo / "src/extension", EXTENSION, repo)
        NAUTILUS.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(repo / "src/nautilus" / NAUTILUS.name, NAUTILUS)
        # keyd's own extension resets app shortcuts on every focus change: replace it.
        set_list("org.gnome.shell", "enabled-extensions",
                 lambda on: [*(e for e in on if e not in ("keyd", UUID)), UUID])
        custom = open_settings(f"{MEDIA_KEYS}.custom-keybinding:{GNOME_CUSTOM}")
        for key, value in FORCE_QUIT.items():
            custom.set_string(key, value)
        set_list(MEDIA_KEYS, "custom-keybindings", lambda on: [*(c for c in on if c != GNOME_CUSTOM), GNOME_CUSTOM])
    if cinnamon:
        copy_desktop_part(repo / "src/cinnamon/applet", APPLET, repo)
        NEMO.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(repo / "src/nemo" / NEMO.name, NEMO)
        add_applet()
        custom = open_settings(f"{CINNAMON_KEYS}.custom-keybinding:"
                               f"/org/cinnamon/desktop/keybindings/custom-keybindings/{CINNAMON_CUSTOM}/")
        for key, value in FORCE_QUIT.items():
            set_value(custom, key, [value] if key == "binding" else value)
        # Written last: Cinnamon reads the shortcut when this list changes.
        set_list(CINNAMON_KEYS, "custom-list", lambda on: [*(c for c in on if c != CINNAMON_CUSTOM), CINNAMON_CUSTOM])
    Gio.Settings.sync()
    print(f"User settings applied. Backup: {BACKUP}")


def add_applet():
    """At the left end of the right side of the first panel, unless it is already somewhere."""
    settings = open_settings("org.cinnamon")
    applets = settings.get_strv("enabled-applets")
    if any(f":{UUID}" in a for a in applets):
        return
    number = settings.get_int("next-applet-id")
    settings.set_int("next-applet-id", number + 1)
    panel = next((a.split(":")[0] for a in applets if ":right:" in a), "panel1")
    settings.set_strv("enabled-applets", [*applets, f"{panel}:right:0:{UUID}:{number}"])


def uninstall():
    state = read_state()
    if state is None:
        sys.exit("Nothing to undo for this user.")
    for name, value in state["shortcuts"].items():
        schema, key = name.rsplit(" ", 1)
        if not available(schema):               # that desktop has been removed since
            continue
        settings = open_settings(schema)
        settings.reset(key) if value is None else set_value(settings, key, value)
    if available("org.gnome.shell"):
        back = ["keyd"] if state["keyd_extension"] else []
        set_list("org.gnome.shell", "enabled-extensions",
                 lambda on: [*(e for e in on if e not in (UUID, *back)), *back])
        remove_custom(MEDIA_KEYS, "custom-keybindings", GNOME_CUSTOM, GNOME_CUSTOM)
    if available("org.cinnamon"):
        set_list("org.cinnamon", "enabled-applets", lambda on: [a for a in on if f":{UUID}" not in a])
        remove_custom(CINNAMON_KEYS, "custom-list", CINNAMON_CUSTOM,
                      f"/org/cinnamon/desktop/keybindings/custom-keybindings/{CINNAMON_CUSTOM}/")
    Gio.Settings.sync()
    shutil.rmtree(EXTENSION, ignore_errors=True)
    shutil.rmtree(APPLET, ignore_errors=True)
    for path in (OLD_AUTOSTART, NAUTILUS, NEMO):
        saved = BACKUP / path.name
        if saved.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(saved, path)
        else:
            path.unlink(missing_ok=True)
        for compiled in (path.parent / "__pycache__").glob(f"{path.stem}.*"):
            compiled.unlink()
    shutil.rmtree(BACKUP.parent)
    print("User settings restored.")


def remove_custom(schema, key, entry, path):
    set_list(schema, key, lambda on: [c for c in on if c != entry])
    if not open_settings(schema).get_strv(key):
        open_settings(schema).reset(key)
    custom = open_settings(f"{schema}.custom-keybinding:{path}")
    for name in FORCE_QUIT:
        custom.reset(name)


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
