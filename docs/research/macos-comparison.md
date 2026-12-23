# The keyboard compared with macOS (2026-12-23)

Apple's general shortcut list and Chrome's Mac list, gone through one by one. Matched shortcuts are in the README; this page holds what the pass changed, what behaves differently, and what can't be matched.

## Missed at first, added in this pass

**One of these could lose files.** ⇧⌘⌫ empties the Trash on a Mac, but in Files it arrived as Shift+Delete, which deletes the selected files permanently (after a question). It now does nothing.

| On a Mac | Was | Now |
|---|---|---|
| ⌥ + letter types ©, é, ñ, –, … | Did nothing useful | Works, on the US layout. ⌥E, ⌥U, ⌥N, ⌥I, ⌥` accent the next letter |
| ⌃↑, ⌃↓ and the Mission Control key (F3) | ⌃↑ only | All three |
| Launchpad key (F4) | Nothing | App grid, or the menu on Mint |
| ⌘F3 show the desktop | Nothing | Works |
| ⌥⌘Esc force quit | Nothing | Opens System Monitor |
| ⌥⌘Space search in Finder | Nothing | Opens Files |
| ⌃⌥Space next input source | Unreachable | Works |
| ⌃⌘F full screen | Only apps that know F11 | Any window |
| ⌘. cancel | Nothing | Escape; in terminals it interrupts |
| ⌥↑, ⌥↓ by paragraph | Nothing | Works |
| ⌥Return line break in a cell or message | Would have been lost with ⌥ characters | Kept |
| ⌃⇧⌘3, ⌃⇧⌘4 screenshot to the clipboard | Nothing | Works |
| Right ⌥ together with ⌘ | Ignored | Same as left ⌥ |
| Browser: ⌥⌘U, ⌥⌘C, ⌥⌘B, ⌥⌘F, ⇧⌘J, ⇧⌘H, ⇧⌘⌫ | Linux meaning or nothing | Source, inspect, bookmarks, web search, downloads, home, clear data |
| Files: ⌘D, ⌘Y, ⇧⌘H, ⌥⌘S, ⌥⌘⌫ | Bookmark, nothing | Duplicate, Quick Look, home, sidebar, delete immediately |
| ⌥⇧ + volume keys, small steps | Nothing | Works on GNOME; Cinnamon has no small steps |
| Terminal: ⌘A | Nothing | Select all |

## Works, but differently

| Shortcut | Difference |
|---|---|
| ⌘H | Minimises. Linux desktops can't hide an app |
| ⌘Tab on Mint | Lists windows, not apps. ⌘Tab then Q quits an app on GNOME only |
| ⌃↓ | All windows on GNOME, all workspaces on Mint; neither can show just one app's windows |
| ⌥⌘Esc | System Monitor, where you end the app yourself |
| ⇧⌘3 on Mint | Opens the screenshot tool with the picture, and doesn't save it by itself |
| ⌥ characters | In terminals and code editors left ⌥ stays Alt, for their own shortcuts. Right ⌥ types characters there. A few characters differ from Apple's layout |
| ⌃K then ⌃Y | ⌃K deletes; ⌃Y doesn't bring it back, ⌘Z does |
| ⌃V, ⌃T, ⌃O, ⌃L | Keep their Linux meaning. ⌃V still pastes |
| ⌘D in Files | Uses the clipboard, so it replaces what was copied |
| Home, End | Start and end of line, as on Linux. On a Mac they scroll |
| ⌃Space | Goes to the app (code completion). On a Mac it's the previous input source; ⌃⌥Space works |
| ⌘←, ⌘→ in browsers | Always start and end of line. Chrome on a Mac also uses them for back and forward; ⌘[ and ⌘] work |
| ⌘1, ⌘2 in Files | List and grid on GNOME; a Mac has them the other way round |

## Not possible from the keyboard layer

- **Fn/Globe shortcuts**, and Dictation and Do Not Disturb on newer Magic Keyboards: keyd drops their key codes (T-006). Fn with arrows, delete and the F keys works, because the kernel handles it.
- **⌃click as right click:** the click comes from the mouse or trackpad, which this doesn't touch.
- **⌥⌘V to move a file:** use ⌘X and ⌘V.
- **The menu bar and Dock focus keys** (⌃F2, ⌃F3): there is no global menu bar (T-008).
- **No Linux counterpart:** hide others (⌥⌘H), minimise or close all windows of an app (⌥⌘M, ⌥⌘W), Empty Trash, Finder's shortcuts to single folders (⇧⌘D, ⇧⌘O, ⌥⌘L), ⌥ with a media key to open its settings page.

## Layouts other than US

The installer changes "English (US)" to "English (Macintosh)" and touches no other language. Many have a Macintosh variant in the same list under Settings, Keyboard, Input Sources. Until you pick it, ⌥ types whatever AltGr types on that layout.

## Clashes found by running the real desktops

- Super+Shift+number starts an app from the panel, on Mint and in Zorin's taskbar. Screenshots are sent as Super+Print instead.
- Super+` belongs to Mint's window list. ⌘` is sent as Alt+`.
- Super+L opens Cinnamon's debugger, so the installer frees it for the lock screen.

## Sources

- [Mac keyboard shortcuts](https://support.apple.com/en-us/102650), [Finder](https://support.apple.com/guide/mac-help/mchlp1236/mac), [Chrome](https://support.google.com/chrome/answer/157179)
- The `mac` variant in `/usr/share/X11/xkb/symbols/us`
