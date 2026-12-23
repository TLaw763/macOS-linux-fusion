"""The macOS keyboard layout, expressed as keyd configuration.

Pure functions, no I/O: the service writes what this module returns.

The idea: Command is a layer that behaves as Control unless a key says otherwise,
so every app shortcut works without being listed, and Command+click works too.
Command never reaches the desktop as Super except where a binding asks for it.
Physical Control becomes the secondary key, as on a Mac. Option is AltGr, so it types
special characters when the input source has them, except where Alt means something:
terminals and code editors.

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

# The desktop's side of the M- shortcuts below is set by scripts/user_setup.py.
SEARCH = "macro(leftmeta)"          # a lone Super tap: GNOME's overview, Cinnamon's menu
MISSION_CONTROL = "M-f3"
SWITCH_APPS = "swapm(app_switch, M-tab)"
SWITCH_WINDOWS = "swapm(win_switch, A-`)"   # Super+` belongs to Cinnamon's panel

# Command shortcuts that belong to the desktop, the same in every app.
DESKTOP_CMD = {
    "tab": SWITCH_APPS,
    "`": SWITCH_WINDOWS,
    "space": SEARCH,
    "h": "M-h",                     # hide: Linux desktops can only minimise
    "m": "M-h",
    "scale": "M-d",                 # Command+Mission Control key: show the desktop
}
DESKTOP_CMD_SHIFT = {
    "tab": "swapm(app_switch, M-S-tab)",
    "`": "swapm(win_switch, A-S-`)",
    # Not Super+Shift+number: panels and docks use that to open their apps.
    "3": "M-sysrq",                 # screenshot
    "4": "M-S-sysrq",               # part of the screen
    "5": "M-S-sysrq",
    "q": "C-A-delete",              # log out, asks first
    "[": "C-pageup",                # previous / next tab
    "]": "C-pagedown",
}
DESKTOP_CMD_CTL = {
    "q": "M-l",                     # lock
    "f": "M-f11",                   # full screen, for any app
    "space": "C-.",                 # emoji picker
    # Window tiling, which on Linux sits on Super+arrows.
    "left": "M-left", "right": "M-right", "up": "M-up", "down": "M-down",
}
DESKTOP_CTL = {
    "left": "C-A-left",             # previous / next workspace
    "right": "C-A-right",
    "up": MISSION_CONTROL,
    "down": "M-S-f3",               # App Exposé
}
# The keys Apple prints on F3 and F4.
APPLE_KEYS = {"scale": MISSION_CONTROL, "dashboard": "M-a", "search": SEARCH}

LETTERS = [*string.ascii_lowercase, *string.digits]
CMD_OPT = {
    # Spelled out, because Option alone is AltGr and Linux apps expect Ctrl+Alt.
    **{c: f"C-A-{c}" for c in LETTERS},
    "space": "M-e",                 # file manager
    "esc": "C-S-esc",               # force quit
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
    ".": "esc",
}
OPT = {
    "left": "C-left",
    "right": "C-right",
    "up": "C-up",                   # by paragraph
    "down": "C-down",
    "backspace": "C-backspace",
    "delete": "C-delete",
    "enter": "A-enter",             # line break inside a cell or message
}
CTL_OPT = {**{c: f"C-A-{c}" for c in LETTERS}, "space": "M-space"}      # next input source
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
    ".": "C-c",                     # interrupt, as in Terminal.app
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
    "cmd+shift.h = A-home",
    "cmd+shift.j = C-j",            # downloads
    "cmd+shift.backspace = C-S-delete",     # clear browsing data
    "cmd+opt.u = C-u",              # page source
    "cmd+opt.c = C-S-c",            # inspect element
    "cmd+opt.b = C-S-o",            # bookmarks
    "cmd+opt.f = C-k",              # search the web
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
    "cmd+shift.h = A-home",
    "cmd.y = space",                # Quick Look
    "cmd.d = macro(C-c C-v)",       # duplicate
    "cmd+opt.backspace = S-delete", # delete immediately, asks first
    # Empty Trash on a Mac. Left alone it would arrive as Shift+Delete, which deletes
    # the selected files for good.
    "cmd+shift.backspace = noop",
    "cmd+opt.s = f9",               # sidebar
]

# What to bind, on top of the plain config, for each kind of focused app.
CONTEXTS = {
    "default": [],
    "browser": BROWSER_BINDS,
    "files": FILES_BINDS,
    # Apps with a built-in terminal: Ctrl+D, Ctrl+K and friends must stay real. Their
    # Mac versions use Option for shortcuts (move line, extra cursors), so it stays Alt.
    "editor": ["control = layer(tctl)", "alt = layer(topt)", "cmd.. = C-.",
               *(f"topt.{k} = {OPT[k]}" for k in ("left", "right", "backspace", "delete"))],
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
        "meta": "layer(cmd)", "alt": "layer(opt)", "altgr": "layer(opt)", "control": "layer(ctl)",
        **APPLE_KEYS,
    })
    lines += _section("cmd:C", CMD)
    lines += _section("opt:G", OPT)
    lines += _section("ctl:C", {**(CTL_TEXT if ctrl_text_keys else {}), **DESKTOP_CTL})
    lines += _section("tcmd:C", TERMINAL_CMD)
    lines += _section("topt:A", TERMINAL_OPT)
    lines += _section("tctl:C", DESKTOP_CTL)
    # While Command is still held after the first Tab, as in the macOS switcher.
    lines += _section("app_switch:M", {
        "tab": "M-tab", "right": "M-right", "left": "M-left", "`": "M-S-tab",
    })
    lines += _section("win_switch:A", {"`": "A-`"})
    for cmd in ("cmd", "tcmd"):
        lines += _section(f"{cmd}+shift", DESKTOP_CMD_SHIFT)
    # The editor context mixes cmd with topt and tctl.
    for cmd, opt, ctl in (("cmd", "opt", "ctl"), ("tcmd", "topt", "tctl"), ("cmd", "topt", "tctl")):
        lines += _section(f"{cmd}+{opt}", CMD_OPT)
        lines += _section(f"{cmd}+{ctl}", DESKTOP_CMD_CTL)
        # Screenshots to the clipboard.
        lines += _section(f"{cmd}+{ctl}+shift", {"3": "M-C-sysrq", "4": "M-C-S-sysrq"})
    # Small volume steps.
    lines += _section("opt+shift", {"volumeup": "S-volumeup", "volumedown": "S-volumedown"})
    lines += _section("ctl+opt", CTL_OPT)
    lines += _section("tctl+topt", CTL_OPT)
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
