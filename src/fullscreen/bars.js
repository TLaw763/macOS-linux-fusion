// Hides the top bar over a full-screen window, and slides it in when the pointer pushes against
// that edge of the screen. A taskbar or dock that reserves its own space is treated the same way.
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {PressureBarrier} from 'resource:///org/gnome/shell/ui/layout.js';

// How hard to push, in pixels of movement past the edge within PUSH_MS. Touching it isn't
// enough, or the bar would cover browser tabs every time the pointer went near them.
const PUSH_PX = 50;
const PUSH_MS = 1000;
const SLIDE_MS = 200;
const POLL_MS = 100;
const LEAVE_POLLS = 3;
const LEAVE_MARGIN = 8;

const layout = Main.layoutManager;

export class Bars {
    constructor(inSpace) {
        this._inSpace = inSpace;
        this._shown = new Map();        // bar -> whether it was last told to show
        this._solid = new Map();        // bar -> its own style, while ours replaces it
        this._barriers = [];
        this._revealed = null;
    }

    destroy() {
        this._setRevealed(null);
        this._clearBarriers();
        for (const bar of this._shown.keys()) {
            const child = bar.get_first_child();
            child?.remove_all_transitions();
            child?.set({translation_x: 0, translation_y: 0});
            this._setSolid(bar, false);
        }
        this._shown.clear();
    }

    onPrimary(rect) {
        const m = layout.primaryMonitor;
        return !!m && rect.x < m.x + m.width && rect.x + rect.width > m.x &&
            rect.y < m.y + m.height && rect.y + rect.height > m.y;
    }

    isBar({actor, trackFullscreen, affectsStruts}) {
        return trackFullscreen && affectsStruts && !!layout.primaryMonitor &&
            layout.findMonitorForActor(actor) === layout.primaryMonitor;
    }

    _isCovered() {
        return global.window_group.visible && (!!layout.primaryMonitor?.inFullscreen || this._inSpace());
    }

    sync() {
        const bars = layout._trackedActors.filter(data => this.isBar(data)).map(data => data.actor);
        if (!this._isCovered() || !bars.includes(this._revealed))
            this._setRevealed(null);
        for (const bar of this._shown.keys()) {
            if (!bars.includes(bar)) {      // a taskbar that was turned off
                this._shown.delete(bar);
                this._solid.delete(bar);
            }
        }
        bars.forEach(bar => this.place(bar));
    }

    /** Shows or hides one bar. The shell calls this through _updateActorVisibility. */
    place(bar) {
        const covered = this._isCovered();
        const show = !covered || this._revealed === bar;
        if (show)
            this._setSolid(bar, covered);
        if (this._shown.get(bar) !== show) {
            const known = this._shown.has(bar);
            this._shown.set(bar, show);
            // A video going full screen must not have the bar sliding over its first frames.
            this._slide(bar, show, known && (show || !layout.primaryMonitor.inFullscreen));
        }
        this._updateBarriers();
    }

    // Moves what is inside the bar, not the bar: its position is what reserves space for it.
    _slide(bar, show, animate) {
        const child = bar.get_first_child();
        const [prop, hidden] = {
            top: ['translation_y', -bar.height], bottom: ['translation_y', bar.height],
            left: ['translation_x', -bar.width], right: ['translation_x', bar.width],
        }[this._edgeOf(bar)];
        if (show)
            bar.show();
        if (!child) {
            bar.visible = show;
            return;
        }
        child.remove_all_transitions();
        child.ease({
            [prop]: show ? 0 : hidden,
            duration: animate ? SLIDE_MS : 0,
            mode: Clutter.AnimationMode.EASE_OUT_QUAD,
            onComplete: () => (bar.visible = show),
        });
    }

    // Themes make the bar see-through. Over an app its text would mix with the app's title bar.
    _setSolid(bar, solid) {
        const child = bar.get_first_child();
        if (!child || solid === this._solid.has(bar))
            return;
        if (solid) {
            const theme = child.get_theme_node();
            const back = theme.get_background_color(), text = theme.get_foreground_color();
            const light = text.red + text.green + text.blue < 384;
            const [r, g, b] = back.alpha > 0 ? [back.red, back.green, back.blue] : Array(3).fill(light ? 250 : 20);
            this._solid.set(bar, child.style);
            child.style = `background-color: rgb(${r}, ${g}, ${b}); ${child.style ?? ''}`;
        } else {
            child.style = this._solid.get(bar);
            this._solid.delete(bar);
        }
    }

    _edgeOf(bar) {
        const m = layout.primaryMonitor;
        const [x, y] = bar.get_transformed_position();
        if (bar.width >= bar.height)
            return y + bar.height / 2 < m.y + m.height / 2 ? 'top' : 'bottom';
        return x + bar.width / 2 < m.x + m.width / 2 ? 'left' : 'right';
    }

    _clearBarriers() {
        this._barriers.forEach(({pressure, barrier}) => {
            pressure.destroy();
            barrier.destroy();
        });
        this._barriers = [];
    }

    // Barriers exist only while there is something to reveal.
    _updateBarriers() {
        const hidden = [...this._shown].filter(([bar, shown]) => !shown && bar !== this._revealed).map(([bar]) => bar);
        const {x, y, width, height} = layout.primaryMonitor ?? {};
        const wanted = this._revealed ? [] : hidden;
        const key = JSON.stringify([x, y, width, height, wanted.map(bar => this._edgeOf(bar))]);
        if (key === this._barriersKey)
            return;
        this._barriersKey = key;
        this._clearBarriers();
        for (const bar of wanted) {
            // The directions a barrier lets through. Without the ones along it, a pointer that was
            // already on the edge sticks there unless it moves away at a right angle.
            const {POSITIVE_X, NEGATIVE_X, POSITIVE_Y, NEGATIVE_Y} = Meta.BarrierDirection;
            const sideways = POSITIVE_X | NEGATIVE_X, upDown = POSITIVE_Y | NEGATIVE_Y;
            const [x1, y1, x2, y2, directions] = {
                top: [x, y, x + width, y, sideways | POSITIVE_Y],
                bottom: [x, y + height, x + width, y + height, sideways | NEGATIVE_Y],
                left: [x, y, x, y + height, upDown | POSITIVE_X],
                right: [x + width, y, x + width, y + height, upDown | NEGATIVE_X],
            }[this._edgeOf(bar)];
            const barrier = new Meta.Barrier({backend: global.backend, x1, y1, x2, y2, directions});
            const pressure = new PressureBarrier(PUSH_PX, PUSH_MS, Shell.ActionMode.NORMAL);
            pressure.addBarrier(barrier);
            // Not from inside the barrier's own signal: revealing the bar destroys the barrier.
            pressure.connect('trigger', () => GLib.idle_add(GLib.PRIORITY_DEFAULT, () => {
                if (this._barriers.some(b => b.barrier === barrier)) {
                    this._setRevealed(bar);
                    this.place(bar);
                }
                return GLib.SOURCE_REMOVE;
            }));
            this._barriers.push({pressure, barrier});
        }
    }

    _setRevealed(bar) {
        if (bar === this._revealed)
            return;
        // On Xorg a full-screen window bypasses the compositor, which would leave the bar invisible.
        if (bar && !this._revealed)
            Meta.disable_unredirect_for_display(global.display);
        else if (!bar)
            Meta.enable_unredirect_for_display(global.display);
        this._revealed = bar;

        if (this._poll)
            GLib.source_remove(this._poll);
        this._poll = 0;
        if (!bar)
            return;
        // Polled, because a menu closing or the pointer entering an app sends the bar no event.
        let away = 0;
        this._poll = GLib.timeout_add(GLib.PRIORITY_DEFAULT, POLL_MS, () => {
            away = this._isInUse(bar) ? 0 : away + 1;
            if (away < LEAVE_POLLS)
                return GLib.SOURCE_CONTINUE;
            this._poll = 0;
            this._setRevealed(null);
            this.sync();
            return GLib.SOURCE_REMOVE;
        });
    }

    _isInUse(bar) {
        if (Main.modalCount > 0)            // one of its menus is open
            return true;
        const [px, py] = global.get_pointer();
        const [x, y] = bar.get_transformed_position();
        return px >= x - LEAVE_MARGIN && px <= x + bar.width + LEAVE_MARGIN &&
            py >= y - LEAVE_MARGIN && py <= y + bar.height + LEAVE_MARGIN;
    }
}
