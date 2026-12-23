"""The macOS keyboard layout, expressed as keyd configuration.

Pure functions, no I/O: the service writes what this module returns.

The idea: Command is a layer that behaves as Control unless a key says otherwise,
so every app shortcut works without being listed, and Command+click works too.
Command never reaches the desktop as Super except where a binding asks for it.
Physical Control becomes the secondary key, as on a Mac.

Layer names: cmd / opt / ctl are the normal ones, tcmd / topt / tctl the terminal
ones. Switching app context rebinds the modifier keys to another set of layers.
keyd allows 32 layers per config, including its 6 built-in ones.
"""
import re
import string

# Virtual keyboards made by other tools (evdev's default uinput id). Their
# shortcuts are already final, so they must not be remapped.
VIRTUAL_IDS = ("0001:0001",)

ID_RE = re.compile(r"[0-9a-f]{4}:[0-9a-f]{4}")
LAYOUTS = ("mac", "pc", "off")

OVERVIEW = "macro(leftmeta)"        # a lone Super tap, which is GNOME's overview key
SWITCH_APPS = "swapm(app_switch, M-tab)"
SWITCH_WINDOWS = "swapm(win_switch, M-`)"

# Command shortcuts that belong to the desktop, the same in every app.
DESKTOP_CMD = {
    "tab": SWITCH_APPS,
    "`": SWITCH_WINDOWS,
    "space": OVERVIEW,
    "h": "M-h",                     # hide: GNOME can only minimise
    "m": "M-h",
}
DESKTOP_CMD_SHIFT = {
    "tab": "swapm(app_switch, M-S-tab)",
    "`": "swapm(win_switch, M-S-`)",
    "3": "M-S-3",
    "4": "M-S-4",
    "5": "M-S-5",
    "q": "C-A-delete",              # log out, asks first
    "[": "C-pageup",                # previous / next tab
    "]": "C-pagedown",
}
DESKTOP_CMD_CTL = {
    "q": "M-l",                     # lock
    "f": "f11",                     # full screen
    "space": "C-.",                 # emoji picker
    # Window tiling, which on Linux sits on Super+arrows.
    "left": "M-left", "right": "M-right", "up": "M-up", "down": "M-down",
}
DESKTOP_CTL = {
    "left": "C-A-left",             # previous / next workspace
    "right": "C-A-right",
    "up": OVERVIEW,                 # Mission Control
}
CMD_OPT = {
    "left": "C-pageup",
    "right": "C-pagedown",
    "i": "C-S-i",                   # developer tools
    "j": "C-S-j",
    "v": "C-S-v",                   # paste without formatting
}

CMD = {
    **DESKTOP_CMD,
    "left": "home",
    "right": "end",
    "up": "C-home",
    "down": "C-end",
    "backspace": "macro(S-home backspace)",
}
OPT = {
    "left": "C-left",
    "right": "C-right",
    "backspace": "C-backspace",
    "delete": "C-delete",
}
# The Emacs-style editing keys every macOS text field understands.
CTL_TEXT = {
    "a": "home",
    "e": "end",
    "b": "left",
    "f": "right",
    "p": "up",
    "n": "down",
    "d": "delete",
    "h": "backspace",
    "k": "macro(S-end delete)",
}

# Terminals: Ctrl+letter means something to the shell, so an unlisted Command
# shortcut must never fall through to it (Cmd+D would close the shell).
TERMINAL_CMD = {
    **{c: f"C-S-{c}" for c in string.ascii_lowercase},
    **{str(n): f"A-{n}" for n in range(1, 10)},
    **DESKTOP_CMD,
    "k": "C-l",                     # clear
    "=": "C-S-=",                   # Ctrl+plus
    "left": "home",
    "right": "end",
    "up": "S-home",                 # top / bottom of the scrollback
    "down": "S-end",
    "backspace": "C-u",
}
TERMINAL_OPT = {
    "left": "A-b",                  # word left / right in bash, zsh and fish
    "right": "A-f",
    "delete": "A-d",
}

BROWSER_BINDS = [
    "cmd.[ = A-left",
    "cmd.] = A-right",
    "cmd.y = C-h",                  # history
    *[f"cmd.{n} = A-{n}" for n in range(1, 10)],
]
FILES_BINDS = [
    "cmd.[ = A-left",
    "cmd.] = A-right",
    "cmd.up = A-up",                # enclosing folder
    "cmd.down = A-down",            # open
    "cmd.i = A-enter",              # Get Info
    "cmd.backspace = delete",       # move to trash
    "cmd+shift.. = C-h",            # hidden files
    "cmd+shift.g = C-l",            # go to folder
]

# What to bind, on top of the plain config, for each kind of focused app.
CONTEXTS = {
    "default": [],
    "browser": BROWSER_BINDS,
    "files": FILES_BINDS,
    # Apps with a built-in terminal: Ctrl+D, Ctrl+K and friends must stay real.
    "editor": ["control = layer(tctl)"],
    "terminal": ["meta = layer(tcmd)", "alt = layer(topt)", "control = layer(tctl)"],
    # Games, virtual machines, remote desktops: every key as printed.
    "passthrough": [
        "leftmeta = layer(meta)",
        "rightmeta = layer(meta)",
        "leftalt = layer(alt)",
        "rightalt = layer(altgr)",
        "control = layer(control)",
    ],
}


def context_binds(context):
    """keyd bind arguments that put every keyboard into this app context."""
    return ["reset", *CONTEXTS[context]]


def _section(name, bindings):
    return [f"[{name}]", *(f"{k} = {v}" for k, v in bindings.items()), ""]


def _body(layout, ctrl_text_keys):
    lines = []
    if layout == "pc":
        # Alt sits next to the space bar on a PC keyboard, where a Mac has Command.
        lines += _section("aliases", {
            "leftalt": "meta", "leftmeta": "alt", "rightalt": "meta", "rightmeta": "altgr",
        })
    lines += _section("main", {
        "meta": "layer(cmd)", "alt": "layer(opt)", "control": "layer(ctl)",
    })
    lines += _section("cmd:C", CMD)
    lines += _section("opt:A", OPT)
    lines += _section("altgr", OPT)     # right Option moves by word too
    lines += _section("ctl:C", {**(CTL_TEXT if ctrl_text_keys else {}), **DESKTOP_CTL})
    lines += _section("tcmd:C", TERMINAL_CMD)
    lines += _section("topt:A", TERMINAL_OPT)
    lines += _section("tctl:C", DESKTOP_CTL)
    # While Command is still held after the first Tab, as in the macOS switcher.
    lines += _section("app_switch:M", {
        "tab": "M-tab", "right": "M-right", "left": "M-left", "`": "M-S-tab",
    })
    lines += _section("win_switch:M", {"`": "M-`"})
    for cmd, opt, ctl in (("cmd", "opt", "ctl"), ("tcmd", "topt", "tctl")):
        lines += _section(f"{cmd}+shift", DESKTOP_CMD_SHIFT)
        lines += _section(f"{cmd}+{opt}", CMD_OPT)
        lines += _section(f"{cmd}+{ctl}", DESKTOP_CMD_CTL)
    lines += _section("cmd+tctl", DESKTOP_CMD_CTL)      # the editor context mixes both
    return lines


def render(keyboards, ctrl_text_keys=True):
    """Return {file name: content} for /etc/keyd.

    keyboards maps "vendor:product" to a layout from LAYOUTS; anything not listed
    is treated as "mac": the Command or Windows key is Command, as macOS does.
    """
    for kid, layout in keyboards.items():
        if not ID_RE.fullmatch(kid) or layout not in LAYOUTS:
            raise ValueError(f"bad keyboard entry {kid!r}: {layout!r}")
    header = ["# Generated by macOS-linux-fusion. Changes here are overwritten.", "[ids]"]
    off = sorted(k for k, v in keyboards.items() if v == "off")
    pc = sorted(k for k, v in keyboards.items() if v == "pc")
    files = {
        "mlf-mac.conf": [*header, "*", *(f"-{i}" for i in (*VIRTUAL_IDS, *off)), "",
                         *_body("mac", ctrl_text_keys)],
    }
    if pc:
        # k: matches the keyboard only, not a trackpad sharing its id.
        files["mlf-pc.conf"] = [*header, *(f"k:{i}" for i in pc), "",
                                *_body("pc", ctrl_text_keys)]
    return {name: "\n".join(lines) for name, lines in files.items()}
