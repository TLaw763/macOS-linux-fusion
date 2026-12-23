"""Runs the generated layout through keyd's real engine and checks what the desktop receives.

Needs a C compiler and the keyd source (2.5.0 and 2.6.0 both pass):
    KEYD_SRC=/path/to/keyd CC=gcc python3 -m unittest discover tests
"""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src/service"))
import mlf_keymap as km  # noqa: E402

KEYD_SRC = os.environ.get("KEYD_SRC")
MODS = {"leftcontrol": "C", "rightcontrol": "C", "leftmeta": "M", "rightmeta": "M",
        "leftalt": "A", "rightalt": "G", "leftshift": "S", "rightshift": "S"}
PHYSICAL = {"cmd": "leftmeta", "opt": "leftalt", "ctl": "leftcontrol", "shift": "leftshift",
            "rcmd": "rightmeta", "ropt": "rightalt"}


def chords(events):
    """Each non-modifier press, with the modifiers held at that moment. A modifier
    tapped alone on top of nothing shows as e.g. "<M>": Super opens the overview and
    Alt focuses menus, so those matter. A lone Control does nothing and is left out:
    keyd lifts it before sending a key that shouldn't carry it, such as Home."""
    held, out, alone = [], [], None
    for ev in events:
        key, state = ev.split()
        mod = MODS.get(key)
        if mod:
            if state == "down":
                alone = mod if not held else None
                held.append(mod)
            else:
                if alone == mod != "C" and held == [mod]:
                    out.append(f"<{mod}>")
                alone = None
                held.remove(mod)
        elif state == "down":
            alone = None
            out.append("-".join([*sorted(held), key]))
    assert not held, f"modifiers left stuck: {held} in {events}"
    return out


class Unit(unittest.TestCase):
    def test_layers_fit_keyd(self):
        for text in km.render({"1234:5678": "pc"}).values():
            sections = [l for l in text.splitlines() if l.startswith("[") and l.endswith("]")]
            layers = {s.strip("[]").split(":")[0] for s in sections} - {"ids", "aliases"}
            self.assertLessEqual(len(layers | {"main", "control", "shift", "alt", "meta", "altgr"}), 32)
            self.assertLessEqual(len(sections), 32)

    def test_ids(self):
        files = km.render({"05ac:024f": "pc", "0c45:8006": "off", "004c:0267": "mac"})
        self.assertIn("\nk:05ac:024f\n", files["mlf-pc.conf"])
        self.assertIn("\n-0c45:8006\n", files["mlf-mac.conf"])
        self.assertNotIn("mlf-pc.conf", km.render({}))

    def test_rejects_injection(self):
        for kid, layout in (("*\n[main]", "pc"), ("05ac:024f", "x\n"), ("05ac:024f\n", "pc"), ("05AC:024F", "pc")):
            with self.assertRaises(ValueError):
                km.render({kid: layout})


@unittest.skipUnless(KEYD_SRC, "set KEYD_SRC to the keyd source to run the engine tests")
class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.bin = f"{cls.tmp.name}/harness"
        src = pathlib.Path(KEYD_SRC) / "src"
        subprocess.run([os.environ.get("CC", "cc"), '-DDATA_DIR=""', "-iquote", str(src), "-Werror=implicit-function-declaration", "-o", cls.bin,
                        str(ROOT / "tests/engine/harness.c"),
                        *(str(src / f"{f}.c") for f in ("keyboard", "string", "macro", "config", "log",
                                                        "ini", "keys", "unicode"))], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def press(self, combos, context="default", layout="mac", ctrl_text=True):
        """combos like "cmd+c"; "cmd+tab,tab" keeps the modifiers held for later keys."""
        files = km.render({"1234:5678": "pc"}, ctrl_text)
        conf = pathlib.Path(self.tmp.name) / "test.conf"
        conf.write_text(files[f"mlf-{layout}.conf"])
        script = [f"bind {b}" for b in km.context_binds(context)]
        swap = {"leftmeta": "leftalt", "leftalt": "leftmeta"} if layout == "pc" else {}
        for combo in combos:
            first, *rest = combo.split(",")
            *mods, key = first.split("+")
            mods = [PHYSICAL[m] for m in mods]
            if key in PHYSICAL:
                mods, key = [*mods, PHYSICAL[key]], None
            mods = [swap.get(m, m) for m in mods]
            script += [f"{m} down" for m in mods]
            for k in ([key] if key else []) + rest:
                script += [f"{k} down", f"{k} up"]
            script += [f"{m} up" for m in reversed(mods)] + ["--"]
        done = subprocess.run([self.bin, str(conf)], input="\n".join(script) + "\n",
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return [chords(p.split("\n")[:-1] if p else []) for p in
                (s.removeprefix("\n") for s in done.stdout.split("--")[:-1])]

    def check(self, table, **kw):
        for combo, got in zip(table, self.press(list(table), **kw)):
            with self.subTest(combo=combo, **kw):
                self.assertEqual(" ".join(got), table[combo])

    GUI = {
        "cmd+c": "C-c", "cmd+v": "C-v", "cmd+z": "C-z", "cmd+shift+z": "C-S-z", "cmd+b": "C-b",
        "rcmd+c": "C-c", "cmd+left": "home", "cmd+shift+left": "S-home", "cmd+down": "C-end",
        "cmd+backspace": "S-home backspace", "opt+left": "C-left", "opt+shift+right": "C-S-right",
        "ropt+left": "C-left", "opt+backspace": "C-backspace", "opt+f": "G-f", "ropt+f": "G-f", "opt+shift+e": "G-S-e", "opt+up": "C-up", "opt+enter": "A-enter",
        "opt+shift+volumeup": "S-volumeup", "opt+shift+backspace": "C-S-backspace", "cmd+opt+shift+v": "C-S-v",
        "cmd+h": "M-h", "cmd+shift+3": "M-sysrq", "cmd+shift+4": "M-S-sysrq", "cmd+ctl+q": "M-l", "ctl+cmd+f": "M-f11", "cmd+.": "esc",
        "ctl+shift+cmd+4": "C-M-S-sysrq", "shift+cmd+ctl+3": "C-M-sysrq", "cmd+opt+m": "A-C-m", "cmd+ropt+m": "A-C-m",
        "ctl+opt+space": "M-space", "opt+ctl+c": "A-C-c", "cmd+opt+esc": "C-S-esc", "cmd+opt+space": "M-e",
        "scale": "M-f3", "cmd+scale": "M-d", "dashboard": "M-a", "search": "<M>", "ctl+down": "M-S-f3",
        "ctl+cmd+left": "M-left",
        "cmd+opt+left": "C-pageup", "cmd+shift+]": "C-pagedown", "ctl+left": "A-C-left",
        "ctl+shift+left": "A-C-S-left", "ctl+tab": "C-tab", "ctl+c": "C-c",
        "ctl+a": "home", "ctl+shift+e": "S-end", "ctl+k": "S-end delete",
    }

    def test_gui(self):
        self.check(self.GUI)

    def test_pc_keyboard_is_identical(self):
        self.check({k: v for k, v in self.GUI.items() if "rcmd" not in k and "ropt" not in k}, layout="pc")

    def test_switchers_and_overview(self):
        self.check({"cmd+tab": "M-tab", "cmd+tab,tab,tab": "M-tab M-tab M-tab", "cmd+shift+tab": "M-S-tab",
                    "cmd+tab,`": "M-tab M-S-tab", "cmd+`,`": "A-` A-`", "cmd+shift+`": "A-S-`", "cmd+space": "<M>", "ctl+up": "M-f3", "cmd+tab,q": "M-tab M-q"})

    def test_command_works_after_switching(self):
        self.assertEqual(self.press(["cmd+tab,tab", "cmd+c", "ctl+c"])[1:], [["C-c"], ["C-c"]])

    def test_command_tap_is_not_super(self):
        self.assertNotIn("<M>", self.press(["cmd"])[0])

    def test_terminal(self):
        self.check({"cmd+c": "C-S-c", "cmd+v": "C-S-v", "cmd+t": "C-S-t", "cmd+d": "C-S-d", "cmd+k": "C-l",
                    "cmd+1": "A-1", "cmd+tab": "M-tab", "cmd+shift+4": "M-S-sysrq", "ctl+c": "C-c", "ctl+d": "C-d",
                    "ctl+a": "C-a", "ctl+z": "C-z", "opt+left": "A-b", "opt+backspace": "A-backspace",
                    "ctl+right": "A-C-right", "cmd+.": "C-c", "opt+f": "A-f", "opt+.": "A-.", "ropt+3": "G-3",
                    "ctl+cmd+f": "M-f11", "cmd+opt+esc": "C-S-esc", "ctl+up": "M-f3"}, context="terminal")

    def test_terminal_never_leaks_control_letters(self):
        letters = [f"cmd+{c}" for c in "abcdefgijlnopqrstuvwxyz"]
        for combo, got in zip(letters, self.press(letters, context="terminal")):
            self.assertEqual(got, [f"C-S-{combo[-1]}"])

    def test_terminal_on_pc_keyboard(self):
        self.check({"cmd+c": "C-S-c", "ctl+c": "C-c", "opt+left": "A-b"}, context="terminal", layout="pc")

    def test_browser_files_editor(self):
        self.check({"cmd+[": "A-left", "cmd+1": "A-1", "cmd+l": "C-l", "cmd+shift+t": "C-S-t",
                    "cmd+opt+i": "C-S-i", "cmd+opt+u": "C-u", "cmd+shift+j": "C-j", "cmd+shift+h": "A-home",
                    "cmd+shift+backspace": "C-S-delete", "cmd+opt+c": "C-S-c", "cmd+opt+f": "C-k"}, context="browser")
        self.check({"cmd+up": "A-up", "cmd+down": "A-down", "cmd+backspace": "delete", "cmd+o": "C-o",
                    "cmd+shift+.": "C-h", "cmd+shift+n": "C-S-n",
                    "cmd+d": "C-c C-v", "cmd+y": "space", "cmd+opt+backspace": "S-delete",
                    "cmd+shift+backspace": "", "cmd+opt+s": "f9"}, context="files")
        self.check({"cmd+c": "C-c", "ctl+d": "C-d", "ctl+a": "C-a", "cmd+ctl+f": "M-f11",
                    "cmd+.": "C-.", "opt+up": "A-up", "opt+shift+down": "A-S-down", "opt+left": "C-left", "opt+z": "A-z",
                    "cmd+opt+f": "A-C-f", "cmd+opt+left": "C-pageup"}, context="editor")

    def test_passthrough_is_as_printed(self):
        for layout in ("mac", "pc"):
            phys = ["leftmeta", "leftalt", "leftcontrol", "rightalt", "rightmeta"]
            conf = pathlib.Path(self.tmp.name) / "p.conf"
            conf.write_text(km.render({"1234:5678": "pc"})[f"mlf-{layout}.conf"])
            script = [f"bind {b}" for b in km.context_binds("passthrough")]
            script += [x for m in phys for x in (f"{m} down", "c down", "c up", f"{m} up")]
            out = subprocess.run([self.bin, str(conf)], input="\n".join(script) + "\n",
                                 capture_output=True, text=True, check=True).stdout.split("\n")[:-1]
            self.assertEqual(chords(out), ["M-c", "A-c", "C-c", "G-c", "M-c"], layout)

    def test_ctrl_text_keys_off(self):
        self.check({"ctl+a": "C-a", "ctl+f": "C-f", "ctl+left": "A-C-left"}, ctrl_text=False)


if __name__ == "__main__":
    unittest.main()
