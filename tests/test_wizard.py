"""The wizard's engine, run on a copy of the repo with a stand-in for the keyboard installer."""
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
UUID = "macos-linux-fusion-fullscreen@tlaw763"
STUB = '#!/bin/bash\nset -e\nsudo bash -c "echo root half $1"\necho "user half $1"\n'


class Wizard(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = pathlib.Path(folder.name)
        self.repo, self.home, self.bin = (self.tmp / n for n in ("repo", "home", "bin"))
        shutil.copytree(ROOT / "src", self.repo / "src")
        shutil.copy(ROOT / "setup.sh", self.repo)
        (self.repo / "scripts").mkdir()
        (self.repo / "install.sh").write_text(STUB)
        self.home.mkdir()
        self.bin.mkdir()
        self.script("gnome-shell", "echo GNOME Shell 46.0")
        self.env = {"HOME": str(self.home), "PATH": f"{self.bin}:/usr/bin:/bin", "GSETTINGS_BACKEND": "keyfile",
                    "XDG_DATA_DIRS": "/usr/local/share:/usr/share"}
        self.extension = self.home / ".local/share/gnome-shell/extensions" / UUID

    def script(self, name, body):
        path = self.bin / name
        path.write_text(f"#!/bin/bash\n{body}\n")
        path.chmod(0o755)

    def run_(self, *cmd, code=0):
        r = subprocess.run(cmd, env=self.env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        # GLib warns on stderr when the machine is out of file watchers. Only read it for our own errors.
        return (r.stderr if code else r.stdout).strip()

    def cli(self, *args, code=0):
        return self.run_("/usr/bin/python3", "-I", str(self.repo / "src/wizard/features.py"), *args, code=code)

    def python(self, code):
        """Runs code with the copy's `features` module loaded."""
        start = f"import sys; sys.path.insert(0, {str(self.repo / 'src/wizard')!r}); import features as f\n"
        return self.run_("/usr/bin/python3", "-c", start + code)

    def enabled(self):
        return self.run_("gsettings", "get", "org.gnome.shell", "enabled-extensions")

    def status(self, key):
        return next(line.split()[1] for line in self.cli("list").splitlines() if line.startswith(key))

    def test_fullscreen_round_trip(self):
        self.run_("gsettings", "set", "org.gnome.shell", "enabled-extensions", "['a@b']")
        self.run_("gsettings", "set", "org.gnome.shell", "disabled-extensions", f"['{UUID}', 'c@d']")
        self.assertEqual(self.status("fullscreen"), "absent")
        for _ in range(2):
            self.cli("add", "fullscreen")
        self.assertEqual(self.enabled(), f"['a@b', '{UUID}']")
        self.assertEqual(self.run_("gsettings", "get", "org.gnome.shell", "disabled-extensions"), "['c@d']")
        self.assertEqual(self.status("fullscreen"), "installed")

        (self.repo / "src/fullscreen/bars.js").write_text("// newer\n")
        self.assertEqual(self.status("fullscreen"), "outdated")
        self.cli("add", "fullscreen")
        self.assertEqual((self.extension / "bars.js").read_text(), "// newer\n")

        self.cli("remove", "fullscreen")
        self.assertEqual(self.enabled(), "['a@b']")
        self.assertFalse(self.extension.exists())

    def test_wrong_desktop(self):
        self.script("gnome-shell", "echo GNOME Shell 50.1")
        self.assertIn("Made for GNOME 46; this is GNOME 50", self.cli("add", "fullscreen", code=1))
        self.assertFalse(self.extension.exists())

    def test_without_gnome(self):
        # Linux Mint: no GNOME Shell, and none of its settings either.
        schemas = self.tmp / "share/glib-2.0/schemas"
        schemas.mkdir(parents=True)
        (schemas / "x.gschema.xml").write_text("<schemalist/>")
        self.run_("glib-compile-schemas", str(schemas))
        self.env["XDG_DATA_DIRS"] = str(self.tmp / "share")
        out = self.python("f.gnome_version = lambda: None; k, s = f.FEATURES\n"
                          "print(s.status(), s.unsupported(), sep='|')")
        self.assertEqual(out, "absent|Needs the GNOME desktop, as on Zorin OS")
        self.python("f.FEATURES[1].remove(print)")

    def test_uninstall_when_switched_off(self):
        self.script("sudo", 'exec "$@"')
        self.cli("add", "fullscreen")
        self.run_("gsettings", "set", "org.gnome.shell", "enabled-extensions", "[]")
        self.run_("gsettings", "set", "org.gnome.shell", "disabled-extensions", f"['{UUID}']")
        self.run_("bash", str(self.repo / "setup.sh"), "--uninstall")
        self.assertFalse(self.extension.exists())
        self.assertEqual(self.run_("gsettings", "get", "org.gnome.shell", "disabled-extensions"), "@as []")

    def test_plan(self):
        out = self.python("""
k, s = f.FEATURES
k.status = lambda: 'installed'
s.status = lambda: 'outdated'
show = lambda *wanted: print([(a, x.key) for a, x in f.plan(set(wanted))])
show('keyboard', 'fullscreen'); show('fullscreen'); show()""")
        self.assertEqual(out.splitlines(), ["[('add', 'fullscreen')]", "[('remove', 'keyboard'), ('add', 'fullscreen')]",
                                            "[('remove', 'keyboard'), ('remove', 'fullscreen')]"])

    def test_keyboard_asks_in_a_window(self):
        self.script("sudo", "echo the terminal sudo was used; exit 1")
        self.script("pkexec", 'echo "asked for" $*; exec "$@"')
        out = self.python("f.FEATURES[0].add(print, graphical=True); f.FEATURES[0].remove(print, graphical=True)")
        self.assertEqual(out.splitlines(), ["asked for bash -c echo root half", "root half", "user half",
                                            "asked for bash -c echo root half --uninstall", "root half --uninstall",
                                            "user half --uninstall"])

    def test_keyboard_password_refused(self):
        self.script("pkexec", "exit 126")
        out = self.python("try: f.FEATURES[0].add(print, graphical=True)\nexcept f.FeatureError as e: print(e)")
        self.assertEqual(out, "The password wasn't given, so the keyboard was left as it was.")

    def test_every_feature_describes_itself(self):
        fields = "key", "title", "summary", "details", "needs_password"
        out = self.python(f"import json; print(json.dumps([[getattr(x, n) for n in {fields}] for x in f.FEATURES]))")
        self.assertTrue(all(all(v is not None and v != "" for v in row) for row in json.loads(out)))


if __name__ == "__main__":
    unittest.main()
