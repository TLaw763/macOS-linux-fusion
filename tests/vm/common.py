"""Fake keyboards and checks, shared by the tests that run as root in the VM. See run.sh."""
import os
import pathlib
import subprocess
import sys
import time
import traceback

import evdev
from evdev import ecodes as e

REPO = pathlib.Path(os.environ["REPO"]).resolve()
USER = os.environ["TEST_USER"]
sys.path.insert(0, str(REPO / "tests"))
from test_keymap import chords  # noqa: E402

KEYS = [*range(1, 128), e.KEY_DASHBOARD]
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


def run(main, on_failure=None):
    global failures
    try:
        main()
    except Exception:
        traceback.print_exc()
        failures += 1
    if failures and on_failure:
        on_failure()
    print("VM TEST PASSED" if not failures else f"VM TEST FAILED ({failures})", flush=True)
