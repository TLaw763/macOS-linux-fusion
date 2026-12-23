// Gives a window its own workspace while it is maximised or full screen: create a desktop, move
// the window there, fill the screen, and undo all three when it is restored.
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';

// Snapping to the top edge maximises just after the drag ends. That isn't the button either.
const AFTER_DRAG_MS = 200;
const PLAIN_MODIFIERS = Clutter.ModifierType.MOD1_MASK | Clutter.ModifierType.MOD4_MASK | Clutter.ModifierType.SUPER_MASK;

// window -> {ws, origin, kind}. `origin` is the desktop to go back to. Outlives disable(),
// because locking the screen calls that.
const spaces = new Map();

const isMaximized = win => win.get_maximized() === Meta.MaximizeFlags.BOTH;

function workspaces() {
    const manager = global.workspace_manager;
    return Array.from({length: manager.n_workspaces}, (_, i) => manager.get_workspace_by_index(i));
}

const windowsOn = ws => ws.list_windows().filter(w =>
    w.window_type === Meta.WindowType.NORMAL && !w.is_on_all_workspaces() && !w.skip_taskbar);

export class Spaces {
    constructor(changed) {
        this._changed = changed;
    }

    enable() {
        this._enabled = true;
        this._dragging = false;
        this._dragged = new Set();

        const actors = global.get_window_actors();
        actors.forEach(actor => (actor._mlfShown = true));
        const alive = new Set(actors.map(actor => actor.meta_window));
        for (const [win, {ws}] of spaces) {
            if (alive.has(win) && win.get_workspace() === ws && (isMaximized(win) || win.is_fullscreen()))
                this._watch(win);
            else
                spaces.delete(win);
        }

        global.window_manager.connectObject(
            'map', (_wm, actor) => this._onMap(actor),
            'size-change', (_wm, actor, change) => this._onSizeChange(actor, change), this);
        global.display.connectObject(
            'grab-op-begin', () => this._onDragBegin(),
            'grab-op-end', () => this._onDragEnd(),
            'window-left-monitor', (_display, _monitor, win) => this._later(() => {
                if (spaces.has(win) && !win.is_on_primary_monitor())    // sent to another screen
                    this._retreat(this._forget(win));
            }), this);
        global.workspace_manager.connectObject('active-workspace-changed', () => this._changed(), this);
        this._changed();
    }

    disable() {
        this._enabled = false;
        global.window_manager.disconnectObject(this);
        global.display.disconnectObject(this);
        global.workspace_manager.disconnectObject(this);
        for (const win of spaces.keys())
            win.disconnectObject(this);
        if (this._dragTimer)
            GLib.source_remove(this._dragTimer);
        this._dragTimer = 0;
    }

    isSpace(ws) {
        return this._enabled && [...spaces].some(([win, space]) => space.ws === ws && !win.minimized);
    }

    // Workspaces can't be changed from inside mutter's own resize and map code.
    _later(callback) {
        global.compositor.get_laters().add(Meta.LaterType.BEFORE_REDRAW, () => {
            if (this._enabled)
                callback();
            return GLib.SOURCE_REMOVE;
        });
    }

    _onSizeChange(actor, change) {
        const win = actor.meta_window;
        if (this._dragging) {
            this._dragged.add(win);
            return;
        }
        if (change === Meta.SizeChange.UNMAXIMIZE || change === Meta.SizeChange.UNFULLSCREEN) {
            this._later(() => this._leaveIfRestored(win));
            return;
        }
        const kind = change === Meta.SizeChange.FULLSCREEN ? 'fullscreen' : 'maximize';
        // As on macOS, Option makes the button a plain "zoom". Command covers the tiling shortcuts.
        const plain = kind === 'maximize' && win !== this._toggling && global.get_pointer()[2] & PLAIN_MODIFIERS;
        // A window that isn't on screen yet waits for _onMap.
        if (change !== Meta.SizeChange.MONITOR_MOVE && actor._mlfShown && !plain)
            this._later(() => this._enter(win, kind));
    }

    /** The keyboard's way in and out (Control+Command+F): the same as the maximise button. */
    toggle(win) {
        if (spaces.has(win)) {
            if (win.is_fullscreen())
                win.unmake_fullscreen();
            if (win.get_maximized())
                win.unmaximize(Meta.MaximizeFlags.BOTH);
        } else if (isMaximized(win)) {
            this._enter(win, 'maximize');
        } else if (win.can_maximize()) {
            this._toggling = win;           // its own keys are still held down
            win.maximize(Meta.MaximizeFlags.BOTH);
            this._toggling = null;
        }
    }

    /** Desktops that full-screen windows came from. They stay, even empty, as on macOS. */
    origins() {
        return new Set([...spaces.values()].map(({origin}) => origin).filter(ws => this._isDesktop(ws)));
    }

    _onDragBegin() {
        if (this._dragTimer)
            GLib.source_remove(this._dragTimer);
        this._dragTimer = 0;
        this._dragging = true;
    }

    _onDragEnd() {
        this._dragTimer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, AFTER_DRAG_MS, () => {
            this._dragTimer = 0;
            this._dragging = false;
            this._dragged.forEach(win => this._leaveIfRestored(win));
            this._dragged.clear();
            return GLib.SOURCE_REMOVE;
        });
    }

    _enter(win, kind) {
        const from = win.get_workspace();
        const filled = kind === 'fullscreen' ? win.is_fullscreen() : isMaximized(win);
        if (!from || !filled || spaces.has(win) || win.window_type !== Meta.WindowType.NORMAL ||
            win.is_on_all_workspaces() || !win.is_on_primary_monitor() || !Meta.prefs_get_dynamic_workspaces())
            return;

        const time = global.get_current_time();
        const wasActive = from.active;
        const origin = this._desktopOf(from);
        // After the full-screen apps already there, so they line up in the order they were opened.
        let index = (origin ?? from).index() + 1;
        const all = workspaces();
        while (index < all.length && this.isSpace(all[index]))
            index++;
        const ws = global.workspace_manager.append_new_workspace(false, time);
        global.workspace_manager.reorder_workspace(ws, index);
        spaces.set(win, {ws, origin, kind});
        this._changed();                    // before the move, so the window is resized once
        win.change_workspace(ws);
        if (wasActive)
            ws.activate_with_focus(win, time);
        this._watch(win);
    }

    _watch(win) {
        win.connectObject(
            'unmanaged', () => this._retreat(this._forget(win)),
            'notify::minimized', () => {
                this._changed();
                if (win.minimized)
                    this._retreat(spaces.get(win));
            },
            'workspace-changed', () => {
                const ws = win.get_workspace();     // null while the window is closing
                if (ws && ws !== spaces.get(win)?.ws)
                    this._forget(win);      // moved by hand, for example in the overview
            }, this);
    }

    _forget(win) {
        const space = spaces.get(win);
        spaces.delete(win);
        win.disconnectObject(this);
        this._changed();
        return space;
    }

    _leaveIfRestored(win) {
        const space = spaces.get(win);
        if (!space || win.is_fullscreen() || (space.kind === 'maximize' && isMaximized(win)))
            return;
        this._forget(win);
        const {ws, origin} = space;
        if (!this._isDesktop(origin))
            return;                         // stay: this workspace is an ordinary desktop again
        const wasActive = ws.active;
        windowsOn(ws).filter(w => !spaces.has(w)).forEach(w => w.change_workspace(origin));
        if (wasActive)
            origin.activate_with_focus(win, global.get_current_time());
    }

    // The window closed or was minimised: go back to the desktop instead of showing an empty space.
    _retreat({ws, origin}) {
        this._later(() => {
            if (workspaces().includes(ws) && ws.active && this._isDesktop(origin) && windowsOn(ws).every(w => w.minimized))
                origin.activate(global.get_current_time());
        });
    }

    _onMap(actor) {
        actor._mlfShown = true;
        const win = actor.meta_window;
        this._later(() => {
            // It was full screen when it was last closed, so it is again.
            if (win.is_fullscreen() || isMaximized(win)) {
                this._enter(win, win.is_fullscreen() ? 'fullscreen' : 'maximize');
                return;
            }
            // Another app opened a window while a full-screen one was showing. It belongs on a desktop.
            const ws = win.get_workspace();
            if (!ws || !this.isSpace(ws) || spaces.has(win) || !windowsOn(ws).includes(win) || win.get_transient_for())
                return;
            const tracker = Shell.WindowTracker.get_default();
            const app = tracker.get_window_app(win);
            const owners = [...spaces].filter(([, space]) => space.ws === ws);
            if (owners.some(([owner]) => tracker.get_window_app(owner) === app))
                return;                     // the app's own extra window, such as a sign-in popup
            const desktop = this._desktopOf(ws);
            if (!desktop)
                return;
            const wasActive = ws.active;
            win.change_workspace(desktop);
            if (wasActive)
                desktop.activate_with_focus(win, global.get_current_time());
        });
    }

    _isDesktop(ws) {
        return !!ws && workspaces().includes(ws) && !this.isSpace(ws);
    }

    // The desktop that belongs with a workspace: itself, or where its full-screen window came from.
    _desktopOf(ws) {
        if (!this.isSpace(ws))
            return ws;
        const origin = [...spaces.values()].filter(space => space.ws === ws).map(space => space.origin)
            .find(o => this._isDesktop(o));
        const distance = other => Math.abs(other.index() - ws.index());
        return origin ?? workspaces().filter(other => !this.isSpace(other))
            .sort((a, b) => distance(a) - distance(b))[0] ?? null;
    }
}
