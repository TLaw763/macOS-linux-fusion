"""The macOS Keyboard page in Cinnamon's System Settings, under Hardware.

Cinnamon loads every cs_*.py in its modules folder. The same page for GNOME is
src/extension/prefs.js.
"""
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gio, GLib, Gtk  # noqa: E402

from bin.SettingsWidgets import SidePage  # noqa: E402
from xapp.SettingsWidgets import SettingsPage, SettingsWidget  # noqa: E402

NAME = "org.macoslinuxfusion.Keyboard1"
PATH = "/org/macoslinuxfusion/Keyboard1"
LAYOUTS = (("mac", "Command or Windows key"), ("pc", "Alt key"), ("off", "Don't change this keyboard"))
SHORTCUTS = (
    ("Copy, paste, save, find…", "⌘C  ⌘V  ⌘S  ⌘F"),
    ("Switch windows, or windows of one app", "⌘Tab  ⌘`"),
    ("Menu and search", "⌘Space"),
    ("Hide, close, quit", "⌘H  ⌘W  ⌘Q"),
    ("Start or end of line", "⌘←  ⌘→"),
    ("Previous or next word", "⌥←  ⌥→"),
    ("All windows, all workspaces", "⌃↑  ⌃↓"),
    ("Previous or next workspace", "⌃←  ⌃→"),
    ("Special characters: © ü é", "⌥G  ⌥U U  ⌥E E"),
    ("Screenshot, or part of the screen", "⇧⌘3  ⇧⌘4"),
    ("Force quit", "⌥⌘Esc"),
    ("Lock the screen", "⌃⌘Q"),
)


def row(title, subtitle, control):
    widget = SettingsWidget()
    text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
    text.add(Gtk.Label(label=title, xalign=0))
    if subtitle:
        label = Gtk.Label(label=subtitle, xalign=0, wrap=True, max_width_chars=50)
        label.get_style_context().add_class("dim-label")
        text.add(label)
    control.set_valign(Gtk.Align.CENTER)
    widget.pack_start(text, True, True, 0)
    widget.pack_end(control, False, False, 0)
    return widget


class Module:
    name = "macos_keyboard"
    comment = "Command key shortcuts and the layout of each keyboard"
    category = "hardware"

    def __init__(self, content_box):
        keywords = "keyboard, command, cmd, mac, macos, shortcuts, magic keyboard, option, control"
        self.sidePage = SidePage("macOS Keyboard", "preferences-desktop-keyboard", keywords, content_box, module=self)

    def on_module_selected(self):
        if self.loaded:
            return
        page = SettingsPage()
        self.sidePage.add_widget(page)

        self.error = Gtk.Label(wrap=True, xalign=0, no_show_all=True)
        page.add(self.error)

        mode = page.add_section()
        self.mode, self.ctrl_text = Gtk.Switch(), Gtk.Switch()
        mode.add_row(row("macOS mode", "Shortcuts use Command, and Control takes a secondary role", self.mode))
        mode.add_row(row("Control key text editing",
                         "⌃A and ⌃E go to the start and end of a line, ⌃K deletes the rest of it. "
                         "Terminals and code editors are left alone.", self.ctrl_text))
        self.mode.connect("notify::active", lambda s, _: self.change("SetEnabled", "(b)", s.get_active()))
        self.ctrl_text.connect("notify::active", lambda s, _: self.change("SetCtrlTextKeys", "(b)", s.get_active()))

        boards = page.add_section("Keyboards", "Which key acts as Command. Choose Alt for a PC keyboard, "
                                               "so that Command sits next to the space bar.")
        self.boards = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        boards.add_row(self.boards)

        shortcuts = page.add_section("Shortcuts")
        for title, keys in SHORTCUTS:
            shortcuts.add_row(row(title, None, Gtk.Label(label=keys)))

        self.loading = False
        self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
        self.refresh()
        self.bus.signal_subscribe(None, NAME, "Changed", PATH, None, Gio.DBusSignalFlags.NONE,
                                  lambda *_: self.refresh())
        # Keyboards come and go while the window is open.
        self.input = Gio.File.new_for_path("/dev/input").monitor_directory(Gio.FileMonitorFlags.NONE, None)
        self.input.connect("changed", lambda _m, _f, _o, event: self.refresh() if event in (
            Gio.FileMonitorEvent.CREATED, Gio.FileMonitorEvent.DELETED) else None)

    def show_error(self, error):
        Gio.DBusError.strip_remote_error(error)
        self.error.set_text(f"{error.message}\nRun “mlf doctor” in a terminal to find out why.")
        self.error.show()

    def change(self, method, signature, *args):
        if self.loading:
            return

        def done(bus, result):
            try:
                bus.call_finish(result)
                self.error.hide()
            except GLib.Error as e:
                self.refresh()
                self.show_error(e)
        self.bus.call(NAME, PATH, NAME, method, GLib.Variant(signature, args), None, Gio.DBusCallFlags.NONE,
                      60000, None, done)

    def refresh(self):
        try:
            enabled, ctrl_text, boards = self.bus.call_sync(
                NAME, PATH, NAME, "GetState", None, None, Gio.DBusCallFlags.NONE, 5000, None).unpack()
        except GLib.Error as e:
            self.show_error(e)
            return
        # Set while the page is being filled in, so that isn't taken for a user's change.
        self.loading = True
        self.mode.set_active(enabled)
        self.ctrl_text.set_active(ctrl_text)
        self.ctrl_text.set_sensitive(enabled)
        self.boards.foreach(self.boards.remove)
        for kid, name, layout, connected in boards:
            combo = Gtk.ComboBoxText(sensitive=enabled)
            for key, label in LAYOUTS:
                combo.append(key, label)
            combo.set_active_id(layout)
            combo.connect("changed", lambda c, kid: self.change("SetLayout", "(ss)", kid, c.get_active_id()), kid)
            self.boards.add(row(name, kid if connected else f"{kid}, not connected", combo))
        self.boards.show_all()
        self.loading = False
