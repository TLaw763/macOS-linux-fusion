"""Finder's Return key in Nemo: renames the selected file instead of opening it.

Command+Down and Command+O open; the keyboard mode sends Alt+Down and Ctrl+O, which
Nemo already knows.
"""
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Nemo", "3.0")
from gi.repository import Gdk, GObject, Gtk, Nemo  # noqa: E402

FILE_VIEWS = ("NemoIconView", "NemoCompactView", "NemoListView", "NemoView")


def in_file_view(widget):
    """Not a text field, the sidebar or a button, where Return keeps its meaning."""
    if widget is None or isinstance(widget, Gtk.Editable):
        return False
    while widget is not None:
        if GObject.type_name(widget) in FILE_VIEWS:
            return True
        widget = widget.get_parent()
    return False


class MacOSFilesShortcuts(GObject.GObject, Nemo.LocationWidgetProvider):
    def get_widget(self, uri, window):
        """Nemo asks every time a window shows a folder; there is nothing to add to it."""
        if not getattr(window, "mlf_return_renames", False):
            window.mlf_return_renames = True
            window.connect("key-press-event", self.on_key)
        return None

    def on_key(self, window, event):
        mods = event.state & Gtk.accelerator_get_default_mod_mask()
        if event.keyval not in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) or mods or not in_file_view(window.get_focus()):
            return False
        return Gtk.accel_groups_activate(window, Gdk.KEY_F2, Gdk.ModifierType(0))
