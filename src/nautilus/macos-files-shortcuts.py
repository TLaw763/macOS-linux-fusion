"""Finder keys in GNOME Files: Return renames, Command+Down and Command+O open.

The keyboard mode sends Alt+Down and Ctrl+O for the last two; Super is kept for
when the mode is off.
"""
import gi

gi.require_version("Nautilus", "4.0")
gi.require_version("Gtk", "4.0")
from gi.repository import GObject, Gtk, Nautilus  # noqa: E402


class MacOSFilesShortcuts(GObject.GObject, Nautilus.MenuProvider):
    _applied = False

    def _apply(self):
        app = Gtk.Application.get_default()
        if self._applied or app is None:
            return []
        app.set_accels_for_action("view.rename", ["Return", "F2"])
        app.set_accels_for_action("view.open-with-default-application",
                                  ["<control>o", "<alt>Down", "<super>o", "<super>Down"])
        self._applied = True
        return []

    def get_background_items(self, *args):
        return self._apply()

    def get_file_items(self, *args):
        return self._apply()
