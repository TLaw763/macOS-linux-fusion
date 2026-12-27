#!/usr/bin/python3 -I
"""The macOS features this project can add, and how to add or remove each one.

  features.py list
  features.py add <feature>
  features.py remove <feature>

The wizard uses the same functions. To offer another feature, add a class and list it in FEATURES.
"""
import contextlib
import filecmp
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
EXTENSIONS = pathlib.Path(GLib.get_user_data_dir()) / "gnome-shell/extensions"


class FeatureError(Exception):
    """A sentence to show the user."""


def shell_settings():
    """GNOME Shell's settings, or None without GNOME: asking for a missing schema ends the program."""
    found = Gio.SettingsSchemaSource.get_default().lookup("org.gnome.shell", True)
    return Gio.Settings.new("org.gnome.shell") if found else None


def gnome_version():
    try:
        out = subprocess.run(["gnome-shell", "--version"], capture_output=True, text=True).stdout
    except FileNotFoundError:
        return None
    found = re.search(r"\d+", out)
    return found and found[0]


@contextlib.contextmanager
def graphical_sudo():
    """An environment where `sudo` asks for the password in a window instead of a terminal."""
    with tempfile.TemporaryDirectory() as folder:
        sudo = pathlib.Path(folder, "sudo")
        sudo.write_text('#!/bin/sh\nexec pkexec "$@"\n')
        sudo.chmod(0o755)
        yield {**os.environ, "PATH": f"{folder}:{os.environ['PATH']}"}


class Keyboard:
    key = "keyboard"
    title = "Keyboard"
    summary = "Command runs your shortcuts, in every app and on every keyboard"
    details = "⌘C, ⌘V, ⌘Tab, ⌘Space and the rest work as on a Mac, and Control takes a secondary role."
    needs_password = True

    def unsupported(self):
        if gnome_version() or (shutil.which("cinnamon") and (REPO / "src/cinnamon").is_dir()):
            return None
        return "Needs the GNOME desktop, as on Zorin OS"

    def status(self):
        return "installed" if shutil.which("mlf", path="/usr/local/bin") else "absent"

    # Only install.sh's public commands, so that it can change without breaking the wizard.
    def _run(self, log, graphical, *args):
        with graphical_sudo() if graphical else contextlib.nullcontext(dict(os.environ)) as env:
            process = subprocess.Popen(
                ["bash", str(REPO / "install.sh"), *args], env=env, text=True, errors="replace",
                stdin=subprocess.DEVNULL if graphical else None, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            for line in process.stdout:
                log(line.rstrip())
            code = process.wait()
        if graphical and code in (126, 127):        # pkexec: prompt closed, or not allowed
            raise FeatureError("The password wasn't given, so the keyboard was left as it was.")
        if code:
            raise FeatureError("The keyboard installer stopped with an error. The details say why.")

    def add(self, log, graphical=False):
        self._run(log, graphical)

    def remove(self, log, graphical=False):
        self._run(log, graphical, "--uninstall")


class GnomeExtension:
    """A feature that is one GNOME extension in this repo."""
    needs_password = False
    source: pathlib.Path

    def __init__(self):
        self.metadata = json.loads((self.source / "metadata.json").read_text())
        self.uuid = self.metadata["uuid"]
        self.target = EXTENSIONS / self.uuid

    def unsupported(self):
        version, wanted = gnome_version(), self.metadata["shell-version"]
        if not version:
            return "Needs the GNOME desktop, as on Zorin OS"
        if version not in wanted:
            return f"Made for GNOME {', '.join(wanted)}; this is GNOME {version}"
        return None

    def _set_enabled(self, enabled):
        shell = shell_settings()
        for name, present in (("enabled-extensions", enabled), ("disabled-extensions", False)):
            before = shell.get_strv(name)
            after = [e for e in before if e != self.uuid] + [self.uuid] * present
            if set(after) != set(before):
                shell.set_strv(name, after)
        Gio.Settings.sync()

    def status(self):
        shell = shell_settings()
        if not shell or self.uuid not in shell.get_strv("enabled-extensions"):
            return "absent"
        names = sorted(p.name for p in self.source.iterdir())
        if not self.target.is_dir() or sorted(p.name for p in self.target.iterdir()) != names:
            return "outdated"
        same, *_ = filecmp.cmpfiles(self.source, self.target, names, shallow=False)
        return "installed" if len(same) == len(names) else "outdated"

    def add(self, log, graphical=False):
        shutil.rmtree(self.target, ignore_errors=True)
        shutil.copytree(self.source, self.target)
        self._set_enabled(True)
        log(f"Installed {self.target}")

    def remove(self, log, graphical=False):
        if shell_settings():
            self._set_enabled(False)
        shutil.rmtree(self.target, ignore_errors=True)
        log(f"Removed {self.target}")


class FullScreen(GnomeExtension):
    key = "fullscreen"
    title = "Full screen"
    summary = "The maximise button gives an app its own full-screen desktop"
    details = "Move between desktops as usual. Push the pointer against the top of the screen for the top bar."
    source = REPO / "src/fullscreen"


FEATURES = [Keyboard(), FullScreen()]


def plan(wanted):
    """What to do so that exactly the features in `wanted` are there: [(action, feature)]."""
    steps = []
    for feature in FEATURES:
        status = feature.status()
        if feature.key in wanted and status != "installed":
            steps.append(("add", feature))
        elif feature.key not in wanted and status != "absent":
            steps.append(("remove", feature))
    return steps


def main(args):
    by_key = {f.key: f for f in FEATURES}
    match args:
        case ["list"]:
            for f in FEATURES:
                print(f"{f.key:12}{f.status():12}{f.unsupported() or f.summary}")
        case ["add" | "remove" as action, key] if key in by_key:
            feature = by_key[key]
            if action == "add" and (reason := feature.unsupported()):
                sys.exit(reason)
            getattr(feature, action)(print)
            print("Log out and back in to finish.")
        case _:
            sys.exit(__doc__.strip())


if __name__ == "__main__":
    if os.geteuid() == 0:
        sys.exit("Run this as your normal user, not root.")
    try:
        main(sys.argv[1:])
    except FeatureError as e:
        sys.exit(str(e))
