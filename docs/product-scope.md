# Product scope

## Problem
Linux desktops copy the Windows keyboard: Control runs the shortcuts and Super belongs to the system. The owner's hands know macOS. The earlier fix translated 14 Command shortcuts and left the rest.

## Users
The owner, on a MacBook Pro 11,5 and a desktop, both on Zorin OS 18.2. Since D-011 also people on Linux Mint.

## What it does (in scope)
1. Command is the main shortcut key everywhere; Control is secondary, as on macOS.
2. Works below the desktop, so the login screen and consoles are included.
3. Any keyboard works when it connects; Apple, Mac-layout and PC-layout keyboards are set per keyboard.
4. A switch and settings in the desktop.
5. Can be removed completely, restoring what was there.

Later: other macOS features (see the tracker's ideas).

## Non-goals
- A kernel module or a patched GNOME Settings package.
- Desktops other than GNOME and Cinnamon (D-011).
- Copying Apple's artwork, fonts or sounds.

## Success criteria
A week of normal work without reaching for the Linux shortcut, and without turning the mode off.

## What exists already
The owner's earlier private setup (feature reference; the libinput quirk file and the idea of the Files extension come from it).
