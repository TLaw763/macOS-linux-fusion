"""Runs as root inside the test VM. See run.sh."""
import os
import pathlib
import subprocess
import sys
import time

import evdev
from evdev import ecodes as e

REPO = pathlib.Path(os.environ["REPO"]).resolve()
USER = os.environ["TEST_USER"]
sys.path.insert(0, str(REPO / "tests"))
from test_keymap import chords  # noqa: E402

KEYS = [k for k in range(1, 128)]
failures = 0


def check(what, got, want):
    global failures
    ok = got == want
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {what}" + ("" if ok else f": got {got!r}, want {want!r}"), flush=True)


def sh(*cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=60, **kw)


def board(name, vendor, product, mouse=False):
    caps = {e.EV_KEY: [e.BTN_LEFT, e.BTN_RIGHT], e.EV_REL: [e.REL_X, e.REL_Y]} if mouse else {e.EV_KEY: KEYS}
    dev = evdev.UInput(caps, name=name, vendor=vendor, product=product, version=1)
    time.sleep(1)               # let udev, then keyd, pick it up
    return dev


def find(name):
    for path in evdev.list_devices():
        dev = evdev.InputDevice(path)
        if dev.name == name:
            return dev
    raise LookupError(name)


def typed(dev, combo, source="keyd virtual keyboard"):
    """Press a combo on a fake keyboard; return what the desktop sees from `source`."""
    out = find(source)
    keys = [getattr(e, f"KEY_{k.upper()}") for k in combo.split("+")]
    for k, v in [(k, 1) for k in keys] + [(k, 0) for k in reversed(keys)]:
        dev.write(e.EV_KEY, k, v)
        dev.syn()
        time.sleep(0.01)
    time.sleep(0.15)
    names = {"leftctrl": "leftcontrol"}
    events = []
    try:
        for ev in out.read():
            if ev.type == e.EV_KEY and ev.value < 2:
                key = e.KEY[ev.code]
                key = (key if isinstance(key, str) else key[0])[4:].lower()
                events.append(f"{names.get(key, key)} {'down' if ev.value else 'up'}")
    except BlockingIOError:
        pass
    out.close()
    return " ".join(chords(events))


def grabbed(name):
    dev = find(name)
    try:
        dev.grab()
        dev.ungrab()
        return False
    except OSError:
        return True
    finally:
        dev.close()


def as_user_at_screen(*cmd):
    """Run in a real login session on the screen, like the desktop does."""
    return sh("systemd-run", "--quiet", "--wait", "--pipe", "--collect", f"--uid={USER}", "-p", "PAMName=login",
              "-p", "TTYPath=/dev/tty1", "-p", "StandardError=inherit", "-E", "XDG_SEAT=seat0", "-E", "XDG_VTNR=1", *cmd)


def snapshot():
    paths = [*pathlib.Path("/etc/keyd").glob("*"), *pathlib.Path("/etc/systemd/system/keyd.service.d").glob("*")]
    return {str(p): p.read_text() for p in paths}


def main():
    print(next(l for l in open("/etc/os-release") if l.startswith("PRETTY_NAME")).strip(),
          sh("keyd.rvaiya", "--version").stdout.strip(), "Python", sys.version.split()[0], flush=True)
    if pathlib.Path("/etc/keyd/mlf-mac.conf").exists():
        print("this machine already has it: removing it from the copy first", flush=True)
        check("removing the existing installation", sh("bash", str(REPO / "install.sh"), "--root-uninstall").returncode, 0)
    before = snapshot()
    print("starting from:", ", ".join(before), flush=True)
    apple = board("Apple Internal Keyboard", 0x05AC, 0x0274)
    trackpad = board("Fake Trackpad", 0x05AC, 0x0274, mouse=True)

    done = sh("bash", str(REPO / "install.sh"), "--root-install")
    print(done.stdout + done.stderr, flush=True)
    check("installer succeeds", done.returncode, 0)
    check("only our keyd config is left", sorted(os.listdir("/etc/keyd")), ["mlf-mac.conf"])

    check("Apple: Cmd+C", typed(apple, "leftmeta+c"), "C-c")
    check("Apple: Cmd+Tab", typed(apple, "leftmeta+tab"), "M-tab")
    check("Apple: Option+Left", typed(apple, "leftalt+left"), "C-left")
    check("trackpad sharing the keyboard's id is left alone", grabbed("Fake Trackpad"), False)

    magic = board("Magic Keyboard", 0x004C, 0x0267)
    check("Magic Keyboard works when it connects", typed(magic, "leftmeta+v"), "C-v")
    pc = board("Generic PC Keyboard", 0x1234, 0x5678)
    check("PC keyboard: Windows key is Command by default", typed(pc, "leftmeta+c"), "C-c")

    check("mlf layout pc", sh("mlf", "layout", "1234:5678", "pc").returncode, 0)
    time.sleep(0.5)
    check("PC keyboard set to pc: Alt+C copies", typed(pc, "leftalt+c"), "C-c")
    check("... and Win+Left moves by word", typed(pc, "leftmeta+left"), "C-left")
    check("... while the Apple keyboard keeps its layout", typed(apple, "leftmeta+c"), "C-c")

    denied = sh("runuser", "-u", USER, "--", "mlf", "off")
    check("a user who isn't at the screen is refused", (denied.returncode, "Not allowed" in denied.stderr), (1, True))
    allowed = as_user_at_screen("/usr/bin/gdbus", "call", "--system", "-d", "org.macoslinuxfusion.Keyboard1",
                                "-o", "/org/macoslinuxfusion/Keyboard1",
                                "-m", "org.macoslinuxfusion.Keyboard1.SetContext", "terminal")
    check("the user at the screen may set the app context", (allowed.returncode, allowed.stderr.strip()), (0, ""))
    check("terminal: Cmd+C copies", typed(apple, "leftmeta+c"), "C-S-c")
    check("terminal: Ctrl+C interrupts", typed(apple, "leftctrl+c"), "C-c")
    check("terminal: PC keyboard too", typed(pc, "leftalt+c"), "C-S-c")

    check("mlf layout off", sh("mlf", "layout", "1234:5678", "off").returncode, 0)
    time.sleep(0.5)
    check("a keyboard set to off is not touched", grabbed("Generic PC Keyboard"), False)

    before_off = sh("systemctl", "show", "-p", "MainPID", "keyd").stdout
    check("mlf off", as_user_at_screen("/usr/local/bin/mlf", "off").returncode, 0)
    time.sleep(0.5)
    check("mode off releases every keyboard", [grabbed("Apple Internal Keyboard"), grabbed("Magic Keyboard")],
          [False, False])
    check("mlf on", sh("mlf", "on").returncode, 0)
    time.sleep(0.5)
    check("mode on again works", typed(magic, "leftmeta+c"), "C-S-c")
    check("keyd never restarted meanwhile", sh("systemctl", "show", "-p", "MainPID", "keyd").stdout, before_off)

    sh("systemctl", "restart", "keyd", "mlf-keyboardd")
    time.sleep(1.5)
    check("settings survive a restart", (typed(apple, "leftmeta+c"), grabbed("Generic PC Keyboard")), ("C-c", False))
    print(sh("mlf", "doctor").stdout, flush=True)
    check("doctor is happy", sh("mlf", "doctor").returncode, 0)

    again = sh("bash", str(REPO / "install.sh"), "--root-install")
    check("installing again keeps settings", (again.returncode, "left alone" in sh("mlf", "status").stdout), (0, True))

    gone = sh("bash", str(REPO / "install.sh"), "--root-uninstall")
    check("uninstaller succeeds", gone.returncode, 0)
    check("the previous setup is back exactly", snapshot(), before)
    time.sleep(1)
    check("and works", typed(apple, "leftmeta+c"), "C-c")
    if failures:
        print(sh("journalctl", "-b", "-u", "keyd", "-u", "mlf-keyboardd", "-u", "polkit", "--no-pager", "-n", "60").stdout)


try:
    main()
except Exception as err:
    import traceback
    traceback.print_exc()
    failures += 1
print("VM TEST PASSED" if not failures else f"VM TEST FAILED ({failures})", flush=True)
