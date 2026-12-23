"""A real Cinnamon session on Xorg, driven only by fake keyboards. Runs as root in the VM, see run.sh.

Two halves, so they can run at the same time: "desktop" (typing, windows, menu, workspaces) and
"apps" (Files, Terminal, settings page, lock screen, uninstalling).

Every shortcut goes the whole way: fake Apple keyboard, keyd, Xorg, Cinnamon or an app.
"""
import json
import os
import pathlib
import pwd
import subprocess
import time

from evdev import ecodes as e

from common import REPO, USER, board, check, run, sh

UID = pwd.getpwnam(USER).pw_uid
HOME = pathlib.Path(pwd.getpwnam(USER).pw_dir)
ENV = {"HOME": str(HOME), "USER": USER, "PATH": "/usr/local/bin:/usr/bin:/bin", "DISPLAY": ":0", "LANG": "C.UTF-8",
       "XDG_RUNTIME_DIR": f"/run/user/{UID}", "DBUS_SESSION_BUS_ADDRESS": f"unix:path=/run/user/{UID}/bus",
       "XDG_CURRENT_DESKTOP": "X-Cinnamon", "LIBGL_ALWAYS_SOFTWARE": "1"}
OUT = pathlib.Path("/out")
WINDOW = "global.display.focus_window"
APPLET = "imports.ui.appletManager.getRunningInstancesForUuid('macos-linux-fusion@tlaw763')[0]"

# A window with one text field that keeps writing what it holds to a file.
FIELD = """
import sys, gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk
name, file = sys.argv[1:]
GLib.set_prgname(name); Gdk.set_program_class(name)
w = Gtk.Window(title=name, default_width=500, default_height=300)
t = Gtk.TextView(); w.add(t); b = t.get_buffer()
b.connect("changed", lambda *_: open(file, "w").write(b.get_property("text")))
w.show_all(); w.present(); Gtk.main()
"""


def user(*cmd, wait=True):
    kw = dict(user=UID, group=pwd.getpwnam(USER).pw_gid, env=ENV, cwd=HOME, extra_groups=[])
    if not wait:
        return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
    return subprocess.run(cmd, capture_output=True, text=True, timeout=30, **kw)


def js(code):
    """Run JavaScript inside Cinnamon."""
    done = user("gdbus", "call", "--session", "-d", "org.Cinnamon", "-o", "/org/Cinnamon", "-m", "org.Cinnamon.Eval", code)
    text = done.stdout.strip()
    if not text.startswith("(true"):
        return f"error: {text} {done.stderr.strip()}"
    value = text[len("(true, '"):-len("')")].replace("\\\\", "\\")
    return json.loads(value) if value else None


def until(test, seconds=6):
    end = time.time() + seconds
    while time.time() < end:
        if test():
            return True
        time.sleep(0.15)
    return False


def expect(what, test, seconds=6, detail=lambda: ""):
    ok = until(test, seconds)
    check(what, ok or f"no {detail()}", True)
    return ok


def focused():
    return js("global.display.focus_window ? global.display.focus_window.get_wm_class() : null")


def keys(dev, *combos, gap=0.12):
    """Each combo is "leftmeta+c"; "leftmeta+tab,tab" holds the first keys for the later ones."""
    for combo in combos:
        first, *rest = combo.split(",")
        *held, key = [getattr(e, f"KEY_{k.upper()}") for k in first.split("+")]
        for k in held:
            dev.write(e.EV_KEY, k, 1), dev.syn(), time.sleep(0.02)
        for k in [key, *(getattr(e, f"KEY_{k.upper()}") for k in rest)]:
            dev.write(e.EV_KEY, k, 1), dev.syn(), time.sleep(0.03)
            dev.write(e.EV_KEY, k, 0), dev.syn(), time.sleep(0.03)
        for k in reversed(held):
            dev.write(e.EV_KEY, k, 0), dev.syn(), time.sleep(0.02)
        time.sleep(gap)


def clipboard(code):
    return user("python3", "-c", "import gi; gi.require_version('Gtk', '3.0'); from gi.repository import Gtk, Gdk; "
                f"c = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD); {code}").stdout


def shot(name):
    user("sh", "-c", f"import -window root /tmp/{name}.png")
    if OUT.is_dir():
        sh("cp", f"/tmp/{name}.png", str(OUT / f"cinnamon-{name}.png"))


def our_settings():
    """What the installer may change, as gsettings prints it."""
    schemas = ("org.cinnamon.desktop.keybindings", "org.cinnamon.desktop.keybindings.wm",
               "org.cinnamon.desktop.keybindings.media-keys", "org.cinnamon.desktop.input-sources")
    return {s: user("gsettings", "list-recursively", s).stdout for s in schemas} | {
        "applets": user("gsettings", "get", "org.cinnamon", "enabled-applets").stdout}


def field(name):
    file = HOME / f"{name}.txt"
    user("python3", "-c", FIELD, name, str(file), wait=False)
    expect(f"window {name} opens", lambda: focused() == name, 10, focused)
    return lambda: file.read_text() if file.exists() else ""


def session():
    """Log in on the screen and start Cinnamon."""
    subprocess.Popen(["Xorg", ":0", "vt1", "-ac", "-nolisten", "tcp", "-keeptty"],
                     stdout=open("/tmp/xorg.log", "w"), stderr=subprocess.STDOUT)
    expect("Xorg starts", lambda: os.path.exists("/tmp/.X11-unix/X0"), 15)
    subprocess.Popen(["systemd-run", "--quiet", "--wait", "--collect", f"--uid={USER}", "-p", "PAMName=login",
                      "-p", "TTYPath=/dev/tty1", "-p", "StandardOutput=file:/tmp/session.log",
                      "-p", "StandardError=file:/tmp/session.log", "-p", f"WorkingDirectory={HOME}",
                      "-E", "XDG_SEAT=seat0", "-E", "XDG_VTNR=1", "-E", "XDG_SESSION_TYPE=x11", "-E", "DISPLAY=:0",
                      "-E", "XDG_CURRENT_DESKTOP=X-Cinnamon", "-E", "LIBGL_ALWAYS_SOFTWARE=1",
                      # pam_systemd adds a capability that makes the sandbox for drawing icons refuse to start.
                      "setpriv", "--ambient-caps=-all", "--inh-caps=-all", "cinnamon-session", "--session", "cinnamon"])
    expect("Cinnamon starts", lambda: js("!!Main.panelManager && !Main.layoutManager._startingUp") is True, 40,
           lambda: js("Object.keys(Main).length"))


def main():
    apple = board("Apple Internal Keyboard", 0x05AC, 0x0274)
    session()
    user("gsettings", "set", "org.cinnamon.desktop.interface", "icon-theme", "Adwaita")
    before = our_settings()

    # Not among the VM's packages, so a stand-in shows whether the shortcut starts it.
    monitor = pathlib.Path("/usr/local/bin/gnome-system-monitor")
    monitor.write_text("#!/bin/sh\ntouch ~/monitor\n")
    monitor.chmod(0o755)
    done = sh("bash", str(REPO / "install.sh"), "--root-install")
    check("the root half installs", (done.returncode, done.stderr), (0, ""))
    done = user("python3", "-B", str(REPO / "scripts/user_setup.py"), "install", str(REPO))
    check("the user half installs", (done.returncode, done.stderr), (0, ""))
    expect("the applet loads without logging out", lambda: js(f"!!{APPLET}") is True, 10)
    expect("its switch shows the mode is on", lambda: js(f"{APPLET}._switch.state") is True)
    doctor = user("mlf", "doctor")
    check("doctor is happy", doctor.returncode or doctor.stdout.count("ok  "), 4)
    if os.environ["PART"] == "desktop":
        desktop(apple)
    else:
        apps(apple, before)


def desktop(apple):
    one = field("one")
    keys(apple, "h", "i", "leftalt+g", "leftalt+e", "e", "leftalt+8")
    expect("Option types special characters", lambda: one() == "hi©é•", 3, lambda: repr(one()))
    keys(apple, "leftmeta+a", "leftmeta+x")
    expect("Cmd+A, Cmd+X empty the field", lambda: one() == "", 3, lambda: repr(one()))
    keys(apple, "leftmeta+v", "space", "a", "b", "leftalt+left", "x", "leftmeta+left", "y", "leftctrl+e", "z")
    expect("Cmd+V, Option+arrows, Cmd+arrows, Ctrl+E", lambda: one() == "yhi©é• xabz", 3, lambda: repr(one()))

    field("two")
    keys(apple, "leftmeta+tab")
    expect("Cmd+Tab switches window", lambda: focused() == "one", 4, focused)
    field("one")
    title = f"{WINDOW}.get_title() + {WINDOW}.get_id()"
    second = js(title)
    keys(apple, "leftmeta+grave")
    expect("Cmd+` switches between windows of one app", lambda: focused() == "one" and js(title) != second, 4, focused)
    keys(apple, "leftmeta+grave", "leftmeta+h")
    expect("Cmd+H minimises one of them", lambda: js(title) != second)
    keys(apple, "leftmeta+h")
    expect("Cmd+H minimises", lambda: focused() == "two", 4, focused)
    keys(apple, "leftctrl+leftmeta+f")
    expect("Ctrl+Cmd+F is full screen", lambda: js(f"{WINDOW}.is_fullscreen()") is True)
    keys(apple, "leftctrl+leftmeta+f")
    expect("and back", lambda: js(f"{WINDOW}.is_fullscreen()") is False)
    keys(apple, "leftctrl+leftmeta+left")
    expect("Ctrl+Cmd+Left tiles", lambda: js(f"{WINDOW}.get_frame_rect().x === 0 && {WINDOW}.get_frame_rect().width * 2 "
                                             "=== global.screen_width") is True, 4,
           lambda: js(f"[{WINDOW}.get_frame_rect().x, {WINDOW}.get_frame_rect().width, global.screen_width]"))

    menu = "imports.ui.appletManager.getRunningInstancesForUuid('menu@cinnamon.org')[0].menu.isOpen"
    keys(apple, "leftmeta+space")
    expect("Cmd+Space opens the menu", lambda: js(menu) is True)
    time.sleep(0.5)
    shot("menu")
    keys(apple, "leftmeta+space")
    expect("and closes it", lambda: js(menu) is False)
    keys(apple, "dashboard")
    expect("the Launchpad key opens the menu", lambda: js(menu) is True)
    keys(apple, "esc")
    expect("Escape closes it", lambda: js(menu) is False)

    for key, view, name in (("leftctrl+up", "overview", "Ctrl+Up shows all windows"), ("scale", "overview", "F3 does too"),
                            ("leftctrl+down", "expo", "Ctrl+Down shows the workspaces")):
        keys(apple, key)
        expect(name, lambda: js(f"Main.{view}.visible") is True)
        time.sleep(0.6)
        keys(apple, key)
        expect("and again closes it", lambda: js(f"Main.{view}.visible") is False)
        time.sleep(0.6)
    workspace = "global.workspace_manager.get_active_workspace_index()"
    js("Main._addWorkspace(false); global.workspace_manager.n_workspaces")
    keys(apple, "leftctrl+right")
    expect("Ctrl+Right goes to the next workspace", lambda: js(workspace) == 1, 4, lambda: js(workspace))
    keys(apple, "leftctrl+left")
    expect("Ctrl+Left comes back", lambda: js(workspace) == 0, 4, lambda: js(workspace))
    time.sleep(0.5)
    keys(apple, "leftmeta+scale")
    expect("Cmd+F3 shows the desktop", lambda: focused() in (None, "Nemo-desktop"), 4, focused)
    keys(apple, "leftmeta+scale")

    keys(apple, "leftctrl+leftshift+leftmeta+3")
    expect("Ctrl+Shift+Cmd+3 copies a screenshot", lambda: "(1280, 800)" in clipboard(
        "p = c.wait_for_image(); print(p and (p.get_width(), p.get_height()))"), 8)
    keys(apple, "leftshift+leftmeta+3")
    expect("Shift+Cmd+3 opens the screenshot tool", lambda: "creenshot" in str(focused()), 12, focused)
    shot("screenshot")
    keys(apple, "leftmeta+w", "esc")
    keys(apple, "leftalt+leftmeta+esc")
    expect("Option+Cmd+Esc opens the system monitor", (HOME / "monitor").exists)


def apps(apple, before):
    folder = HOME / "stuff"
    user("mkdir", str(folder))
    user("sh", "-c", f"echo a > {folder}/a.txt")
    keys(apple, "leftalt+leftmeta+space")
    expect("Option+Cmd+Space opens Files", lambda: focused() == "Nemo", 30, focused)
    time.sleep(1)
    keys(apple, "leftmeta+w")
    expect("Cmd+W closes it", lambda: focused() != "Nemo", 5, focused)
    user("nemo", str(folder), wait=False)
    expect("Files opens", lambda: focused() == "Nemo", 10, focused)
    time.sleep(1.5)
    names = lambda: sorted(p.name for p in folder.iterdir())   # noqa: E731
    keys(apple, "leftmeta+a", "enter", "b", "enter", gap=0.6)
    expect("Return renames", lambda: names() == ["b.txt"], 5, names)
    keys(apple, "leftmeta+a", "leftmeta+d", gap=0.6)
    expect("Cmd+D duplicates", lambda: len(names()) == 2, 5, names)
    shot("files")
    keys(apple, "leftmeta+a", "leftshift+leftmeta+backspace", gap=0.8)
    check("Shift+Cmd+Delete doesn't touch the files", (len(names()), focused()), (2, "Nemo"))
    keys(apple, "leftmeta+a", "leftmeta+backspace", gap=0.6)
    expect("Cmd+Delete moves to the trash", lambda: names() == [], 5, names)
    keys(apple, "leftmeta+up", gap=0.6)
    expect("Cmd+Up goes to the enclosing folder", lambda: js(f"{WINDOW}.get_title()").startswith(("Home", USER)), 5,
           lambda: js(f"{WINDOW}.get_title()"))
    keys(apple, "leftmeta+w")

    # Terminal
    user("gnome-terminal", wait=False)
    expect("the terminal opens", lambda: focused() == "Gnome-terminal", 15, focused)
    time.sleep(1)
    ran = HOME / "ran"
    keys(apple, *"sleep", "space", *"99", "enter", gap=0.05)
    time.sleep(0.5)
    keys(apple, "leftctrl+c", *"echo", "space", *"m", "enter", "leftmeta+a", "leftmeta+c", gap=0.1)
    text = lambda: clipboard("print(c.wait_for_text())")     # noqa: E731
    expect("Ctrl+C interrupts; Cmd+A and Cmd+C copy everything", lambda: "^C" in text() and "echo m" in text(), 6, text)
    keys(apple, *"touch", "space", *"ran", "leftmeta+dot", *"touch", "space", *"ran", "enter", gap=0.05)
    expect("Cmd+. cancels the line, Return still runs one", ran.exists)
    keys(apple, "leftmeta+w")

    user("mlf", "settings", wait=False)
    expect("the settings page opens", lambda: "macOS" in str(js(f"{WINDOW} && {WINDOW}.get_title()")), 15,
           lambda: js(f"{WINDOW} && {WINDOW}.get_title()"))
    time.sleep(1.5)
    shot("settings")
    js(f"{APPLET}._setEnabled(false)")
    expect("the panel switch turns the mode off", lambda: "mode: off" in user("mlf", "status").stdout)
    js(f"{APPLET}._setEnabled(true)")
    expect("and on", lambda: "mode: on" in user("mlf", "status").stdout)
    js(f"{APPLET}.menu.open()")
    time.sleep(0.7)
    shot("applet")
    js(f"{APPLET}.menu.close()")

    lock = "org.cinnamon.ScreenSaver"
    keys(apple, "leftctrl+leftmeta+q")
    expect("Ctrl+Cmd+Q locks", lambda: "true" in user("gdbus", "call", "--session", "-d", lock, "-o",
                                                      "/org/cinnamon/ScreenSaver", "-m", f"{lock}.GetActive").stdout, 8,
           lambda: user("gdbus", "call", "--session", "-d", lock, "-o", "/org/cinnamon/ScreenSaver", "-m",
                        f"{lock}.GetActive"))

    done = user("python3", "-B", str(REPO / "scripts/user_setup.py"), "uninstall")
    check("the user half uninstalls", (done.returncode, done.stderr), (0, ""))
    check("the root half uninstalls", sh("bash", str(REPO / "install.sh"), "--root-uninstall").returncode, 0)
    after = our_settings()
    for name in before:
        check(f"{name} is as it was", after[name], before[name])
    check("no files are left", [str(p) for p in (HOME / ".local").rglob("*") if "macos" in p.name.lower()
                                and "Trash" not in str(p)], [])


def logs():
    print(pathlib.Path("/tmp/session.log").read_text(errors="replace")[-3500:], pathlib.Path("/tmp/xorg.log").read_text()[-800:])
    print(user("sh", "-c", "ps -eo args | grep -E 'csd|cinnamon' | cut -c1-120; cinnamon-screenshot --help 2>&1 | tail -3; grep -iE 'macos|mlf|error' ~/.xsession-errors ~/.cinnamon/glass.log | tail -20").stdout)


run(main, logs)
