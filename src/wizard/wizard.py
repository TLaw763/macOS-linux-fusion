#!/usr/bin/python3
"""The setup wizard: pick macOS features, and add or remove them. `--manage` skips the welcome."""
import pathlib
import shutil
import subprocess
import sys
import threading

import gi

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import features  # noqa: E402

APP_ID = "org.macoslinuxfusion.Setup"


def button(label, action, *classes):
    b = Gtk.Button(label=label, halign=Gtk.Align.CENTER, css_classes=["pill", *classes])
    b.connect("clicked", lambda _: action())
    return b


class Wizard(Adw.ApplicationWindow):
    def __init__(self, app, manage):
        super().__init__(application=app, title="macOS Features", default_width=640, default_height=620)
        self.pages = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT, vexpand=True)
        view = Adw.ToolbarView(content=self.pages)
        view.add_top_bar(Adw.HeaderBar())
        self.set_content(view)
        self.connect("close-request", lambda _: self.working)     # not halfway through an installation
        self.working = False

        self.start = button("Choose features", lambda: self.pages.set_visible_child_name("choose"), "suggested-action")
        self.pages.add_named(Adw.StatusPage(
            icon_name="preferences-desktop", title="macOS features for Linux", child=self.start,
            description="Pick the parts of macOS you'd like on this computer. "
                        "You can add or remove them later from “macOS Features” in the app list."), "welcome")
        self.build_choose()
        self.build_progress()
        self.done = Adw.StatusPage()
        self.pages.add_named(self.done, "done")
        self.refresh()
        self.pages.set_visible_child_name("choose" if manage else "welcome")

    # Choosing

    def build_choose(self):
        page = Adw.PreferencesPage(vexpand=True)
        group = Adw.PreferencesGroup(title="Features", description="Tick what you want. Untick something to remove it.")
        page.add(group)
        self.checks, self.rows = {}, {}
        for feature in features.FEATURES:
            check = Gtk.CheckButton(valign=Gtk.Align.CENTER)
            check.connect("toggled", lambda _: self.update_summary())
            row = Adw.ActionRow(title=feature.title, activatable_widget=check, use_markup=False)
            row.add_prefix(check)
            group.add(row)
            self.checks[feature.key], self.rows[feature.key] = check, row
        self.summary = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER, css_classes=["dim-label"])
        self.apply = button("Apply", self.start_work, "suggested-action")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        bottom = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=12, margin_bottom=24,
                         margin_start=24, margin_end=24)
        bottom.append(self.summary)
        bottom.append(self.apply)
        box.append(page)
        box.append(bottom)
        self.pages.add_named(box, "choose")

    def refresh(self):
        for feature in features.FEATURES:
            status, reason = feature.status(), feature.unsupported()
            row, check = self.rows[feature.key], self.checks[feature.key]
            row.set_subtitle("\n".join([feature.summary + ".", feature.details, *([reason + "."] if reason else [])]))
            row.set_sensitive(not reason or status != "absent")     # what is installed can always be removed
            check.set_active(status != "absent")
        self.update_summary()

    def steps(self):
        return features.plan({key for key, check in self.checks.items() if check.get_active()})

    def update_summary(self):
        steps = self.steps()
        words = {"absent": "Adds", "outdated": "Updates"}
        parts = [f"{'Removes' if action == 'remove' else words[f.status()]} {f.title.lower()}." for action, f in steps]
        if any(f.needs_password for _, f in steps):
            parts.append("You'll be asked for your password.")
        self.summary.set_label(" ".join(parts) or "Nothing to change.")
        self.apply.set_sensitive(bool(steps))

    # Working

    def build_progress(self):
        self.now = Gtk.Label(css_classes=["title-2"], wrap=True)
        self.log_view = Gtk.TextView(editable=False, cursor_visible=False, monospace=True, left_margin=12,
                                     right_margin=12, top_margin=12, bottom_margin=12, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=36, margin_bottom=24,
                      margin_start=24, margin_end=24)
        box.append(Gtk.Spinner(spinning=True, width_request=32, height_request=32))
        box.append(self.now)
        box.append(Gtk.ScrolledWindow(child=self.log_view, vexpand=True, css_classes=["card"]))
        self.pages.add_named(box, "progress")

    def log(self, line):
        def show():
            text = self.log_view.get_buffer()
            text.insert(text.get_end_iter(), line + "\n")
            self.log_view.scroll_to_mark(text.create_mark(None, text.get_end_iter(), False), 0, False, 0, 0)
        GLib.idle_add(show)

    def start_work(self):
        self.working = True
        self.log_view.get_buffer().set_text("")
        self.pages.set_visible_child_name("progress")
        threading.Thread(target=self.work, args=(self.steps(),), daemon=True).start()

    def work(self, steps):
        finished, error = [], None
        for action, feature in steps:
            name = feature.title.lower()
            GLib.idle_add(self.now.set_label, f"{'Removing' if action == 'remove' else 'Adding'} {name}…")
            try:
                getattr(feature, action)(self.log, graphical=True)
                finished.append(f"{feature.title} {'removed' if action == 'remove' else 'added'}.")
            except Exception as e:      # shown to the user, with the log
                error = str(e)
                self.log(f"{type(e).__name__}: {e}")
                break
        GLib.idle_add(self.finish, finished, error)

    # Finishing

    def finish(self, finished, error):
        self.working = False
        self.refresh()
        buttons = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        if error:
            self.done.set_properties(icon_name="dialog-warning", title="Not everything worked",
                                     description=GLib.markup_escape_text(" ".join([*finished, error])))
            buttons.append(button("Show details", lambda: self.pages.set_visible_child_name("progress")))
            buttons.append(button("Back", lambda: self.pages.set_visible_child_name("choose"), "suggested-action"))
        else:
            self.done.set_properties(icon_name="object-select", title="Log out to finish",
                                     description=GLib.markup_escape_text(" ".join(finished) + " It starts working at your next login."))
            buttons.append(button("Log out…", self.log_out, "suggested-action"))
            buttons.append(button("Later", self.close))
        self.done.set_child(buttons)
        self.pages.set_visible_child_name("done")

    def log_out(self):
        # Both ask for confirmation themselves.
        for command in ("gnome-session-quit", "cinnamon-session-quit"):
            if shutil.which(command):
                subprocess.Popen([command, "--logout"])
                return


class App(Adw.Application):
    def __init__(self, manage=False):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.manage = manage

    def do_activate(self):
        window = self.get_active_window() or Wizard(self, self.manage)
        window.present()


if __name__ == "__main__":
    App("--manage" in sys.argv).run()
