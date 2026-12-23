"""The real service code on a private bus, with a stand-in for keyd and no polkit."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src/service"))
import mlf_keyboardd as svc  # noqa: E402
from gi.repository import Gio, GLib  # noqa: E402

work = pathlib.Path(sys.argv[1])
for i, (vid, pid, name) in enumerate((("05ac", "0274", "Apple Internal Keyboard / Trackpad"),
                                      ("004c", "0267", "Magic Keyboard"), ("0c45", "8006", "X85 Keyboard"))):
    dev = work / f"sys/event{i}/device"
    (dev / "id").mkdir(parents=True)
    (dev / "capabilities").mkdir()
    (dev / "name").write_text(name)
    (dev / "id/vendor").write_text(vid)
    (dev / "id/product").write_text(pid)
    (dev / "capabilities/key").write_text("0 fffffffffffffffe")
keyd = work / "keyd"
keyd.write_text(f'#!/bin/sh\necho "$@" >> {work}/keyd.log\n')
keyd.chmod(0o755)
(work / "etc").mkdir()
board = svc.Keyboard(work / "state.json", work / "etc", str(keyd), work / "sys")
board.apply()
bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
svc.serve(bus, board, lambda *_: True)
Gio.bus_own_name_on_connection(bus, svc.NAME, Gio.BusNameOwnerFlags.NONE, None, None)
GLib.MainLoop().run()
