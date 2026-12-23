#!/usr/bin/python3 -I
"""System service that owns the macOS keyboard mode.

It is the only part that runs as root. The desktop talks to it over D-Bus and can
only pick from fixed choices (on/off, a layout per keyboard, an app context), so
nobody needs access to keyd's own socket, which amounts to root access.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import mlf_keymap as keymap  # noqa: E402

NAME = "org.macoslinuxfusion.Keyboard1"
PATH = "/org/macoslinuxfusion/Keyboard1"
ACTION_CONFIGURE = "org.macoslinuxfusion.keyboard.configure"
ACTION_CONTEXT = "org.macoslinuxfusion.keyboard.context"

XML = f"""
<node>
  <interface name="{NAME}">
    <method name="GetState">
      <arg name="enabled" type="b" direction="out"/>
      <arg name="ctrl_text_keys" type="b" direction="out"/>
      <arg name="keyboards" type="a(sssb)" direction="out"/>
    </method>
    <method name="SetEnabled"><arg name="enabled" type="b" direction="in"/></method>
    <method name="SetCtrlTextKeys"><arg name="enabled" type="b" direction="in"/></method>
    <method name="SetLayout">
      <arg name="keyboard" type="s" direction="in"/>
      <arg name="layout" type="s" direction="in"/>
    </method>
    <method name="SetContext"><arg name="context" type="s" direction="in"/></method>
    <signal name="Changed"/>
  </interface>
</node>
"""

# KEY_1..KEY_0 and KEY_Q..KEY_Y: the same test keyd uses to recognise a keyboard.
KEYBOARD_KEYS = sum(1 << k for k in (*range(2, 12), *range(16, 22)))


class BadRequest(Exception):
    """The caller asked for something that isn't one of the fixed choices."""


def connected_keyboards(sysfs="/sys/class/input"):
    """{"vendor:product": name} for the physical keyboards plugged in or paired."""
    found = {}
    for dev in sorted(pathlib.Path(sysfs).glob("event*/device")):
        try:
            name = (dev / "name").read_text().strip()
            kid = f"{(dev / 'id/vendor').read_text().strip()}:{(dev / 'id/product').read_text().strip()}"
            low_keys = int((dev / "capabilities/key").read_text().split()[-1], 16)
        except (OSError, ValueError, IndexError):
            continue                    # unplugged while we were looking
        if low_keys & KEYBOARD_KEYS != KEYBOARD_KEYS:
            continue
        if name.startswith("keyd virtual") or kid in keymap.VIRTUAL_IDS or "Bluetooth USB Host" in name:
            continue
        # One keyboard can appear as several devices; the shortest name is the plain one.
        if kid not in found or len(name) < len(found[kid]):
            found[kid] = name
    return found


class Keyboard:
    """The mode's state on disk and in keyd. No D-Bus in here."""

    def __init__(self, state_file="/etc/macos-linux-fusion/keyboard.json", keyd_dir="/etc/keyd",
                 keyd_bin=None, sysfs="/sys/class/input"):
        self.state_file = pathlib.Path(state_file)
        self.keyd_dir = pathlib.Path(keyd_dir)
        self.keyd_bin = keyd_bin or shutil.which("keyd.rvaiya") or shutil.which("keyd") or "keyd"
        self.sysfs = sysfs
        self.context = "default"
        self.state = {"enabled": True, "ctrl_text_keys": True, "keyboards": {}}
        self._load()

    def _load(self):
        try:
            saved = json.loads(self.state_file.read_text())
            boards = {k: {"layout": v["layout"], "name": str(v["name"])} for k, v in saved["keyboards"].items()}
            keymap.render({k: v["layout"] for k, v in boards.items()})      # validates
            self.state = {"enabled": bool(saved["enabled"]),
                          "ctrl_text_keys": bool(saved["ctrl_text_keys"]), "keyboards": boards}
        except FileNotFoundError:
            pass
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            print(f"ignoring unreadable {self.state_file}: {e}", file=sys.stderr, flush=True)

    @staticmethod
    def _write(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
        with os.fdopen(fd, "w") as f:
            f.write(text)
            os.fchmod(f.fileno(), 0o644)
        os.replace(tmp, path)

    def _keyd(self, *args):
        subprocess.run([self.keyd_bin, *args], check=True, timeout=5, stdout=subprocess.DEVNULL,
                       stderr=subprocess.PIPE, text=True)

    def apply(self):
        """Make /etc/keyd match the state. Reloads keyd only when something changed,
        because a reload briefly lets go of every keyboard."""
        wanted = {}
        if self.state["enabled"]:
            layouts = {k: v["layout"] for k, v in self.state["keyboards"].items()}
            wanted = keymap.render(layouts, self.state["ctrl_text_keys"])
        changed = False
        for name in ("mlf-mac.conf", "mlf-pc.conf"):
            path = self.keyd_dir / name
            current = path.read_text() if path.exists() else None
            if name in wanted and current != wanted[name]:
                self._write(path, wanted[name])
                changed = True
            elif name not in wanted and current is not None:
                path.unlink()
                changed = True
        if changed:
            self._keyd("reload")
        self._bind()

    def _bind(self):
        if self.state["enabled"]:
            self._keyd("bind", *keymap.context_binds(self.context))

    def _change(self, **changes):
        self.state = {**self.state, **changes}
        self._write(self.state_file, json.dumps(self.state, indent=2) + "\n")
        self.apply()

    def set_enabled(self, enabled):
        self._change(enabled=enabled)

    def set_ctrl_text_keys(self, enabled):
        self._change(ctrl_text_keys=enabled)

    def set_layout(self, kid, layout):
        connected = connected_keyboards(self.sysfs)
        if layout not in keymap.LAYOUTS:
            raise BadRequest(f"layout must be one of {', '.join(keymap.LAYOUTS)}")
        if kid not in connected and kid not in self.state["keyboards"]:
            raise BadRequest("no such keyboard")
        boards = dict(self.state["keyboards"])
        name = connected.get(kid) or boards[kid]["name"]
        if layout == "mac":
            boards.pop(kid, None)       # the default needs no entry
        else:
            boards[kid] = {"layout": layout, "name": name}
        self._change(keyboards=boards)

    def set_context(self, context):
        if context not in keymap.CONTEXTS:
            raise BadRequest(f"context must be one of {', '.join(keymap.CONTEXTS)}")
        self.context = context
        self._bind()

    def keyboards(self):
        """(id, name, layout, connected) for connected and remembered keyboards."""
        connected = connected_keyboards(self.sysfs)
        saved = self.state["keyboards"]
        names = {**{k: v["name"] for k, v in saved.items()}, **connected}
        return [(k, names[k], saved.get(k, {}).get("layout", "mac"), k in connected)
                for k in sorted(names, key=lambda k: names[k].lower())]


def polkit_allows(bus, sender, action, interactive):
    """True if polkit lets this caller do it. The person at the screen may; others need admin."""
    subject = ("system-bus-name", {"name": GLib.Variant("s", sender)})
    reply = bus.call_sync("org.freedesktop.PolicyKit1", "/org/freedesktop/PolicyKit1/Authority",
                          "org.freedesktop.PolicyKit1.Authority", "CheckAuthorization",
                          GLib.Variant("((sa{sv})sa{ss}us)", (subject, action, {}, int(interactive), "")),
                          GLib.VariantType("((bba{ss}))"), Gio.DBusCallFlags.NONE,
                          60000 if interactive else 2000, None)
    return reply.unpack()[0][0]


def serve(bus, keyboard, allowed):
    """Export the D-Bus interface. allowed(sender, action, interactive) -> bool."""
    setters = {
        "SetEnabled": (keyboard.set_enabled, ACTION_CONFIGURE),
        "SetCtrlTextKeys": (keyboard.set_ctrl_text_keys, ACTION_CONFIGURE),
        "SetLayout": (keyboard.set_layout, ACTION_CONFIGURE),
        "SetContext": (keyboard.set_context, ACTION_CONTEXT),
    }

    def on_call(conn, sender, path, iface, method, params, call):
        def fail(kind, message):
            call.return_dbus_error(f"{NAME}.{kind}", message)
        try:
            if method == "GetState":
                s = keyboard.state
                call.return_value(GLib.Variant("(bba(sssb))",
                                               (s["enabled"], s["ctrl_text_keys"], keyboard.keyboards())))
                return
            setter, action = setters[method]
            if not allowed(sender, action, action == ACTION_CONFIGURE):
                return fail("NotAuthorized", "Not allowed to change the keyboard mode")
            setter(*params.unpack())
            if action == ACTION_CONFIGURE:
                conn.emit_signal(None, PATH, NAME, "Changed", None)
            call.return_value(None)
        except BadRequest as e:
            fail("BadRequest", str(e))
        except subprocess.SubprocessError as e:
            detail = (getattr(e, "stderr", None) or str(e)).strip()
            print(f"keyd: {detail}", file=sys.stderr, flush=True)
            fail("KeydFailed", f"keyd did not accept the change: {detail}")
        except (OSError, GLib.Error) as e:
            print(f"{method}: {e}", file=sys.stderr, flush=True)
            fail("Failed", str(e))

    info = Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0]
    bus.register_object(PATH, info, on_call, None, None)


def main():
    keyboard = Keyboard()
    try:
        keyboard.apply()
    except (OSError, subprocess.SubprocessError) as e:
        # keyd may be restarting; the config files are in place either way.
        print(f"could not reach keyd yet: {e}", file=sys.stderr, flush=True)
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
    serve(bus, keyboard, lambda sender, action, interactive: polkit_allows(bus, sender, action, interactive))
    loop = GLib.MainLoop()
    Gio.bus_own_name_on_connection(bus, NAME, Gio.BusNameOwnerFlags.NONE, None, lambda *_: loop.quit())
    loop.run()
    sys.exit("lost the D-Bus name")


if __name__ == "__main__":
    main()
