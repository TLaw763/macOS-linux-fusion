"""Presses the wizard's own buttons, checks each page and saves a picture of it."""
import pathlib
import sys

repo, refuse, out = map(pathlib.Path, sys.argv[1:])
sys.path.insert(0, str(repo / "src/wizard"))
import features  # noqa: E402
import wizard  # noqa: E402
from gi.repository import Adw, GLib, Gtk  # noqa: E402

keyboard, fullscreen = features.FEATURES
state = {"keyboard": "absent"}
keyboard.status = lambda: state["keyboard"]
real_run = keyboard._run


def run(log, graphical, *args):
    real_run(log, graphical, *args)
    state["keyboard"] = "absent" if args else "installed"


keyboard._run = run
failed = 0


def check(what, ok, detail=""):
    global failed
    failed += not ok
    print("ok  " if ok else "FAIL", what, "" if ok else detail, flush=True)


def picture(window, name):
    paintable, snapshot = Gtk.WidgetPaintable(widget=window), Gtk.Snapshot()
    width, height = window.get_width(), window.get_height()
    paintable.snapshot(snapshot, width, height)
    window.get_renderer().render_texture(snapshot.to_node(), None).save_to_png(str(out / f"{name}.png"))


def buttons(widget):
    found = [widget] if isinstance(widget, Gtk.Button) else []
    child = widget.get_first_child()
    while child:
        found += buttons(child)
        child = child.get_next_sibling()
    return found


def script(w):
    """Each yield waits that many milliseconds, or until the function it gives is true."""
    page = w.pages.get_visible_child_name
    yield 800
    check("starts with the welcome", page() == "welcome")
    picture(w, "wizard-welcome")
    w.start.emit("clicked")
    yield 500
    check("nothing is ticked, nothing to do", page() == "choose" and not w.apply.get_sensitive(), w.summary.get_label())
    for c in w.checks.values():
        c.set_active(True)
    yield 800
    check("says what it will do", w.summary.get_label() == "Adds keyboard. Adds full screen. You'll be asked for your password.",
          w.summary.get_label())
    picture(w, "wizard-choose")

    refuse.touch()
    w.apply.emit("clicked")
    yield lambda: page() == "done"
    yield 400
    check("no password: says so and adds nothing", "left as it was" in w.done.get_description()
          and fullscreen.status() == "absent", w.done.get_description())
    picture(w, "wizard-refused")
    refuse.unlink()
    buttons(w.done.get_child())[1].emit("clicked")
    yield 400
    for c in w.checks.values():
        c.set_active(True)
    w.apply.emit("clicked")
    yield 600
    w.close()
    check("can't be closed while working", w.working and w.is_visible())
    picture(w, "wizard-progress")
    yield lambda: page() == "done"
    yield 400
    check("adds both", state["keyboard"] == "installed" and fullscreen.status() == "installed", w.done.get_description())
    picture(w, "wizard-done")
    w.pages.set_visible_child_name("choose")
    check("both are ticked now", all(c.get_active() for c in w.checks.values()) and not w.apply.get_sensitive())
    w.checks["fullscreen"].set_active(False)
    check("removing one doesn't ask for a password", w.summary.get_label() == "Removes full screen.", w.summary.get_label())
    w.apply.emit("clicked")
    yield lambda: page() == "done"
    check("removes one, keeps the other", state["keyboard"] == "installed" and fullscreen.status() == "absent")


def step(steps, app, waited=0):
    try:
        wait = next(steps)
    except StopIteration:
        app.quit()
        return
    if callable(wait):
        def poll(tries=[0]):
            tries[0] += 1
            if wait() or tries[0] > 100:
                step(steps, app)
                return False
            return True
        GLib.timeout_add(100, poll)
    else:
        GLib.timeout_add(wait, lambda: step(steps, app))


app = wizard.App()
app.connect_after("activate", lambda a: step(script(a.get_active_window()), a))
app.run()
sys.exit(1 if failed else 0)
