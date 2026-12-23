# Full-screen desktops: what macOS does and how to get it on GNOME (2026-12-23)

Checked against GNOME Shell 46.0's own source, as shipped in Zorin OS 18.2.

## The choice that matters: maximised or full screen?

On Linux "full screen" (F11) tells the app to hide everything that isn't content. A browser drops its tabs and address bar, a GTK app its title bar, and with it the button to get back. macOS full screen keeps the app's toolbar.

So the window stays **maximised**, on **a workspace of its own**, where the top bar's reserved space is taken away. GNOME stores that reserved space per workspace (`Meta.Workspace.set_builtin_struts`), so other desktops keep theirs. The app keeps its tabs and buttons, and the same button goes back.

The button and ⌃⌘F never use the F11 kind. When an app asks for it itself, for a video for example, that gets its own workspace too, as on macOS.

## What happens when

| On macOS | Here |
|---|---|
| Green button, or ⌃⌘F | Maximise button, or ⌃⌘F: a new workspace, after the desktop and the full-screen apps already there |
| The desktop stays, even empty | The same. GNOME would remove it, so the extension holds on to it |
| An app that was full screen opens full screen again | The same, for any window that opens maximised |
| Green button again | Back on the old desktop, at the old size. The workspace disappears |
| ⌥ + green button zooms | Option or Command held: an ordinary maximise. So is a window dropped on the top edge |
| Pointer to the top shows the menu bar | Push against the top edge: the top bar slides in, solid, over the app. It stays while the pointer is on it or one of its menus is open |
| Another app opens on a desktop | The same. Extra windows of the same app, such as a sign-in popup, stay with it |
| Close or hide the window | Back to the desktop |

Differences:
- GNOME opens a window maximised when it would cover most of the screen anyway. That window gets its own desktop too.
- The app doesn't move down when the bar appears.
- A second screen has no workspaces of its own in GNOME: there, maximise stays maximise.
- With a fixed number of workspaces (GNOME Settings, Multitasking) nothing changes.

## What already exists

Extensions for each half: [Maximize To Workspace](https://extensions.gnome.org/extension/1181/maximize-to-workspace), [Maximized Into Empty Workspace](https://extensions.gnome.org/extension/8226/maximize-to-empty-workspace-2025/) and [Peek Top Bar on Fullscreen](https://extensions.gnome.org/extension/6048/peek-top-bar-on-fullscreen). From their descriptions, the first two keep the top bar in place, and the last one only works in real full screen, where apps lose their toolbars. The two halves have to know about each other, so this is one extension written from scratch.

## Checked with real apps

In a hidden GNOME Shell: Brave keeps its tabs and address bar, fills the screen and goes back. Text Editor resizes as quickly as without the extension (61 to 116 ms with, 69 to 383 ms without). Files fills the screen and goes back.
