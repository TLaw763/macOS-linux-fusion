"""Installs and uninstalls the per-user half in a throwaway home and compares before and after."""
import os
import pathlib
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
WM = "org.gnome.desktop.wm.keybindings"


class UserSetup(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as home:
            env = {"HOME": home, "PATH": os.environ["PATH"], "GSETTINGS_BACKEND": "keyfile",
                   "XDG_DATA_DIRS": "/usr/local/share:/usr/share"}

            def run(*cmd):
                return subprocess.run(cmd, env=env, check=True, capture_output=True, text=True).stdout.strip()

            def files():
                return {str(p.relative_to(home)): p.read_text() for p in pathlib.Path(home).rglob("*")
                        if p.is_file() and "glib-2.0" not in str(p)}

            def settings():
                return [run("gsettings", "list-recursively", s) for s in
                        (WM, "org.gnome.shell.keybindings", "org.gnome.shell")]

            run("gsettings", "set", WM, "switch-to-workspace-left", "['<Control>Left']")
            run("gsettings", "set", "org.gnome.shell", "enabled-extensions", "['a@b', 'keyd']")
            autostart = pathlib.Path(home, ".config/autostart/gnome-keybindings-restore.desktop")
            autostart.parent.mkdir(parents=True)
            autostart.write_text("[Desktop Entry]\n")
            before = files(), settings()

            script = str(ROOT / "scripts/user_setup.py")
            for _ in range(2):      # a second install must not replace the first backup
                run(script, "install", str(ROOT))
            self.assertFalse(autostart.exists())
            self.assertEqual(run("gsettings", "get", "org.gnome.shell", "enabled-extensions"),
                             "['a@b', 'macos-linux-fusion@tlaw763']")
            self.assertEqual(run("gsettings", "get", WM, "switch-to-workspace-left"), "['<Control><Alt>Left']")

            run(script, "uninstall")
            self.assertEqual((files(), settings()), before)


if __name__ == "__main__":
    unittest.main()
