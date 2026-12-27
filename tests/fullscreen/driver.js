import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const UUID = 'macos-linux-fusion-fullscreen@tlaw763';
const SCENARIO = GLib.getenv('MLF_SCENARIO');
const sleep = ms => new Promise(r => GLib.timeout_add(GLib.PRIORITY_DEFAULT, ms, () => (r(), GLib.SOURCE_REMOVE)));
let failed = 0;
const check = (what, ok, detail = '') => {
    failed += !ok;
    console.log(`MLF ${ok ? 'ok  ' : 'FAIL'} ${what} ${ok ? '' : detail}`);
};

async function until(test, ms = 5000) {
    for (let t = 0; t < ms; t += 50) {
        if (test())
            return true;
        await sleep(50);
    }
    return false;
}

async function shot(name) {
    const stream = Gio.File.new_for_path(`${GLib.getenv('MLF_OUT')}/${SCENARIO}-${name}.png`)
        .replace(null, false, Gio.FileCreateFlags.NONE, null);
    await new Promise(r => new Shell.Screenshot().screenshot(true, stream, (o, res) => (o.screenshot_finish(res), r())));
    stream.close(null);
}

// Real app windows. F11 toggles real full screen, as in a browser.
async function open(appId, {maximized = false} = {}) {
    const code = `import gi; gi.require_version("Gtk","4.0")
from gi.repository import Gtk
def go(a):
    w=Gtk.ApplicationWindow(application=a,title="${appId}",default_width=500,default_height=400)
    b=Gtk.HeaderBar(); b.pack_start(Gtk.Button(label="toolbar")); w.set_titlebar(b); w.set_child(Gtk.TextView())
    if ${maximized ? 'True' : 'False'}: w.maximize()
    k=Gtk.EventControllerKey(); k.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
    k.connect("key-pressed",lambda c,v,*_: v==0xffc8 and ((w.unfullscreen if w.is_fullscreen() else w.fullscreen)() or True)); w.add_controller(k)
    w.present()
a=Gtk.Application(application_id="${appId}"); a.connect("activate",go); a.run()`;
    Gio.Subprocess.new(['python3', '-c', code], Gio.SubprocessFlags.NONE);
    const find = () => global.get_window_actors().map(a => a.meta_window).find(w => w.get_wm_class() === appId);
    if (!await until(() => find()?.get_frame_rect().width > 100, 20000))
        throw new Error(`${appId} did not open`);
    return find();
}

async function openAll(...ids) {
    const windows = await Promise.all(ids.map(id => open(id)));
    await settled();
    return windows;
}

const seat = Clutter.get_default_backend().get_default_seat();
let mouse, keys;
const time = () => GLib.get_monotonic_time();
async function moveTo(x, y) {
    mouse.notify_absolute_motion(time(), x, y);
    await sleep(60);
}
async function push(dx, dy, times = 10) {
    for (let i = 0; i < times; i++) {
        mouse.notify_relative_motion(time(), dx, dy);
        await sleep(15);
    }
}
async function click() {
    mouse.notify_button(time(), Clutter.BUTTON_PRIMARY, Clutter.ButtonState.PRESSED);
    await sleep(40);
    mouse.notify_button(time(), Clutter.BUTTON_PRIMARY, Clutter.ButtonState.RELEASED);
    await sleep(40);
}
async function key(symbol, state) {
    const states = state === undefined ? [Clutter.KeyState.PRESSED, Clutter.KeyState.RELEASED] : [state];
    for (const s of states) {
        keys.notify_keyval(time(), symbol, s);
        await sleep(40);
    }
}
// The maximise button in GTK's title bar, second from the right.
async function clickMaximize(win) {
    const {x, y, width} = win.get_frame_rect();
    await moveTo(x + width - 58, y + 23);
    await click();
}

async function drag(x1, y1, x2, y2) {
    await moveTo(x1, y1);
    mouse.notify_button(time(), Clutter.BUTTON_PRIMARY, Clutter.ButtonState.PRESSED);
    await sleep(100);
    for (let i = 1; i <= 20; i++)
        await moveTo(x1 + (x2 - x1) * i / 20, y1 + (y2 - y1) * i / 20);
    await sleep(300);
    mouse.notify_button(time(), Clutter.BUTTON_PRIMARY, Clutter.ButtonState.RELEASED);
    await sleep(300);
}

const mine = () => Main.extensionManager.lookup(UUID);
const manager = global.workspace_manager;
const active = () => manager.get_active_workspace_index();
const at = win => win.get_workspace().index();
const rect = win => {
    const {x, y, width, height} = win.get_frame_rect();
    return `${x},${y} ${width}x${height}`;
};
const FULL = '0,0 1280x900';
const settled = () => sleep(500);
const panelBox = Main.layoutManager.panelBox;
const barShown = () => panelBox.visible && panelBox.get_first_child().translation_y === 0;
const area = i => {
    const r = manager.get_workspace_by_index(i).get_work_area_for_monitor(0);
    return `${r.x},${r.y} ${r.width}x${r.height}`;
};
const state = win => `rect ${win ? rect(win) : '-'} at ${win ? at(win) : '-'}, active ${active()} of ${manager.n_workspaces}, bar ${barShown()}`;

async function goTo(index) {
    manager.get_workspace_by_index(index).activate(global.get_current_time());
    await until(() => active() === index);
    await settled();
}
async function focus(win) {
    win.activate(global.get_current_time());
    await until(() => global.display.focus_window === win);
    await settled();
}
const close = win => win.delete(global.get_current_time());
const isPlain = win => win.get_maximized() === Meta.MaximizeFlags.BOTH && at(win) === 0 && active() === 0 && rect(win) !== FULL;
const inSpace = win => at(win) === 1 && active() === 1 && rect(win) === FULL && !panelBox.visible;

const scenarios = {
    // The maximise button, moving between desktops, locking, and going back.
    async button() {
        const [a, b] = await openAll('test.Alpha', 'test.Beta');
        await focus(b);
        const normal = area(0), small = rect(b);
        check('desktop reserves room for the bar', normal !== FULL, normal);
        await clickMaximize(b);
        check('own workspace, whole screen, no top bar', await until(() => inSpace(b)), state(b));
        await settled();
        check('the other window stays on its desktop', at(a) === 0);
        check('the desktop keeps its room for the bar', area(0) === normal, area(0));
        check('the window keeps its focus', global.display.focus_window === b, `${global.display.focus_window?.title}`);
        await shot('fullscreen');

        await goTo(0);
        check('desktop: the bar is back', barShown(), state(a));
        await shot('desktop');
        await goTo(1);
        check('full screen again: the bar hides', inSpace(b), state(b));
        Main.overview.show();
        await sleep(800);
        check('overview: the bar shows', barShown());
        await shot('overview');
        Main.overview.hide();
        check('overview closed: the bar hides', await until(() => !panelBox.visible, 2000));
        await settled();

        // Locking turns extensions off, unlocking turns them on.
        Main.extensionManager.disableExtension(UUID);
        await until(() => mine().state === 2);
        await settled();
        check('off: the bar and its room are back', barShown() && area(1) === normal, `${area(1)} ${state(b)}`);
        Main.extensionManager.enableExtension(UUID);
        check('on again: still full screen', await until(() => inSpace(b)), state(b));
        await settled();

        await clickMaximize(b);
        check('restore: back on its desktop at its old size, with the bar',
            await until(() => at(b) === 0 && active() === 0 && rect(b) === small && barShown()), `${state(b)}, was ${small}`);
        await settled();
        check('restore: no workspace left behind', manager.n_workspaces === 2, `${manager.n_workspaces}`);
    },

    // The top bar on demand, over a full-screen workspace.
    async bar() {
        const [, b] = await openAll('test.Alpha', 'test.Beta');
        await focus(b);
        const style = panelBox.get_first_child().style;
        await clickMaximize(b);
        await until(() => inSpace(b));
        await settled();
        await moveTo(640, 300);
        await moveTo(640, 1);
        await push(0, -3, 3);
        await sleep(400);
        check('touching the edge lightly does nothing', !panelBox.visible);
        // Full screen can start with the pointer resting on the edge. It must not stick there.
        b.unmaximize(Meta.MaximizeFlags.BOTH);
        await until(() => at(b) === 0);
        await settled();
        await moveTo(640, 0);
        b.maximize(Meta.MaximizeFlags.BOTH);
        await until(() => inSpace(b));
        await settled();
        await push(3, 2, 12);
        const pointer = () => global.get_pointer().slice(0, 2).join(',');
        check('the pointer leaves the edge diagonally', await until(() => pointer() === '676,24', 1000), `at ${pointer()}`);
        await moveTo(640, 5);
        await push(0, -12);
        check('pushing the edge shows it', await until(barShown, 1000), state(b));
        await settled();
        await shot('revealed');
        const {alpha} = panelBox.get_first_child().get_theme_node().get_background_color();
        check('is solid, so the title bar underneath does not shine through', alpha === 255, `${alpha}`);
        check('the window underneath is not resized', rect(b) === FULL, rect(b));
        await sleep(1000);
        check('stays while the pointer is on it', barShown());
        const button = Main.panel.statusArea.quickSettings;
        const [x, y] = button.get_transformed_position();
        await moveTo(x + button.width / 2, y + button.height / 2);
        await click();
        check('clicking opens the system menu', await until(() => button.menu.isOpen, 1000));
        await moveTo(900, 500);
        await sleep(1000);
        await shot('system-menu');
        check('stays while the menu is open', barShown() && button.menu.isOpen);
        await key(Clutter.KEY_Escape);
        await until(() => !button.menu.isOpen, 1000);
        await moveTo(640, 500);
        check('hides once the pointer leaves', await until(() => !panelBox.visible, 2000), state(b));
        await moveTo(640, 5);
        await push(0, -12);
        check('works a second time', await until(barShown, 1000));
        await goTo(0);
        check('its own look is back on the desktop', panelBox.get_first_child().style === style, `${panelBox.get_first_child().style}`);
    },

    // New, closed, minimised and lone windows.
    async windows() {
        const [a, b] = await openAll('test.Alpha', 'test.Beta');
        await focus(b);
        await clickMaximize(b);
        await until(() => inSpace(b));
        await settled();
        const c = await open('test.Gamma');
        check('new app: opens on the desktop', await until(() => at(c) === 0 && active() === 0 && at(b) === 1), state(c));
        close(c);
        await goTo(1);
        b.minimize();
        check('minimise: back to the desktop', await until(() => active() === 0 && barShown()), state(b));
        await settled();
        Main.activateWindow(b);
        check('unminimise: full screen again', await until(() => inSpace(b)), state(b));
        await settled();
        close(b);
        check('close: back to the desktop', await until(() => active() === 0 && barShown() && manager.n_workspaces === 2), state());

        await focus(a);
        await clickMaximize(a);
        check('alone: gets a new desktop too', await until(() => inSpace(a)), state(a));
        await settled();
        check('alone: its old desktop is still there, empty', manager.n_workspaces === 3, state(a));
        const d = await open('test.Delta');
        check('alone: a new app goes to the old desktop', await until(() => at(d) === 0 && active() === 0 && barShown()), state(d));
        await goTo(1);
        await clickMaximize(a);
        check('alone: restores to the old desktop', await until(() => at(a) === 0 && active() === 0 && rect(a) !== FULL && barShown()), state(a));
    },

    // Several apps, each on a desktop of its own.
    async multitask() {
        const wins = await openAll('test.Alpha', 'test.Beta', 'test.Gamma');
        const [a, b, c] = wins;
        const sizes = wins.map(rect);
        const fullAt = (win, i) => at(win) === i && active() === i && rect(win) === FULL && !panelBox.visible;
        for (const [i, win] of wins.entries()) {
            await goTo(0);
            await focus(win);
            await clickMaximize(win);
            check(`app ${i + 1} gets desktop ${i + 2}`, await until(() => fullAt(win, i + 1)), state(win));
            await settled();
        }
        check('the first desktop is still there, empty', manager.n_workspaces === 5 && at(a) === 1 && at(b) === 2, state(c));
        Main.overview.show();
        await sleep(800);
        await shot('overview');
        Main.overview.hide();
        await settled();
        for (const [i, win] of wins.entries()) {
            await goTo(i + 1);
            check(`switching to desktop ${i + 2} shows app ${i + 1}`, fullAt(win, i + 1) && global.display.focus_window === win, state(win));
        }
        await goTo(2);
        close(b);
        check('closing one goes to the first desktop, the others stay', await until(() => active() === 0 && barShown() && at(a) === 1 && at(c) === 2 && rect(a) === FULL), state(a));
        await settled();

        const chord = async () => {
            await key(Clutter.KEY_Super_L, Clutter.KeyState.PRESSED);
            await key(Clutter.KEY_F11);
            await key(Clutter.KEY_Super_L, Clutter.KeyState.RELEASED);
        };
        await goTo(2);
        await chord();
        check('⌃⌘F leaves full screen', await until(() => at(c) === 0 && active() === 0 && rect(c) === sizes[2] && barShown()), state(c));
        await settled();
        await chord();
        check('⌃⌘F is the button, not F11', await until(() => fullAt(c, 2)) && !c.is_fullscreen(), `${state(c)} fullscreen ${c.is_fullscreen()}`);
        await settled();
        await goTo(1);
        await clickMaximize(a);
        await until(() => at(a) === 0);
        await settled();
        await goTo(1);
        await chord();
        check('everything back on one desktop, none left over', await until(() => at(a) === 0 && at(c) === 0 && manager.n_workspaces === 2), state(c));
        check('at their old sizes', rect(a) === sizes[0] && rect(c) === sizes[2], `${rect(a)} ${rect(c)}`);
    },

    // Real full screen (F11, video), and the cases that must stay ordinary.
    async f11() {
        const [, b] = await openAll('test.Alpha', 'test.Beta');
        await focus(b);
        await key(Clutter.KEY_F11);
        check('F11: own workspace', await until(() => b.is_fullscreen() && inSpace(b)), state(b));
        await settled();
        await moveTo(640, 5);
        await push(0, -12);
        check('F11: pushing the edge shows the bar', await until(barShown, 1000), state(b));
        await settled();
        await shot('bar');
        await moveTo(640, 500);
        check('F11: the bar hides again', await until(() => !panelBox.visible, 2000));
        await key(Clutter.KEY_F11);
        check('F11 off: back on the desktop', await until(() => !b.is_fullscreen() && at(b) === 0 && active() === 0 && barShown()), state(b));
        await settled();

        await key(Clutter.KEY_Alt_L, Clutter.KeyState.PRESSED);
        await clickMaximize(b);
        await until(() => b.get_maximized() === Meta.MaximizeFlags.BOTH);
        await key(Clutter.KEY_Alt_L, Clutter.KeyState.RELEASED);
        await settled();
        check('Option + button: plain maximise', isPlain(b) && barShown(), state(b));
        await clickMaximize(b);
        await settled();

        new Gio.Settings({schema_id: 'org.gnome.mutter'}).set_boolean('edge-tiling', true);
        const {x, y, width} = b.get_frame_rect();
        await drag(x + width / 2, y + 23, 640, 0);
        await until(() => b.get_maximized() === Meta.MaximizeFlags.BOTH, 2000);
        await settled();
        check('dropped on the top edge: plain maximise', isPlain(b) && barShown(), state(b));
        const c = await open('test.Gamma', {maximized: true});
        check('opens maximised, as it was last closed: own desktop', await until(() => inSpace(c)), state(c));
        await settled();
        await clickMaximize(c);
        check('and the button takes it out', await until(() => at(c) === 0 && active() === 0 && barShown()), state(c));
    },

    // With Zorin's window tiling, which makes a tile of a window dropped on the top edge.
    async drag() {
        const [, b] = await openAll('test.Alpha', 'test.Beta');
        await focus(b);
        const {x, y, width} = b.get_frame_rect();
        await drag(x + width / 2, y + 23, 640, 0);
        await settled();
        check('dropped on the top edge: a tile on the same desktop', at(b) === 0 && active() === 0 && b.get_frame_rect().width > 1000 && barShown(), state(b));
        await clickMaximize(b);
        check('the button makes the tile full screen', await until(() => inSpace(b)), state(b));
        await settled();
        await drag(640, 23, 640, 400);
        check('dragged out of full screen: back on the desktop', await until(() => at(b) === 0 && active() === 0 && barShown()), state(b));
        await shot('after');
    },

    // With a second screen, whose windows show on every workspace.
    async monitors() {
        const second = () => 1 - Main.layoutManager.primaryIndex;
        const [, b, c] = await openAll('test.Alpha', 'test.Beta', 'test.Gamma');
        c.move_to_monitor(second());
        await focus(c);
        await clickMaximize(c);
        await until(() => c.get_maximized() === Meta.MaximizeFlags.BOTH);
        await settled();
        const there = rect(c);
        check('second screen: a plain maximise', c.get_monitor() === second() && active() === 0 && manager.n_workspaces === 2 && barShown(), state(c));
        await focus(b);
        await clickMaximize(b);
        const m = Main.layoutManager.primaryMonitor;
        const fills = () => rect(b) === `${m.x},${m.y} ${m.width}x${m.height}`;
        check('first screen: own workspace, whole screen', await until(() => at(b) === 1 && fills() && !panelBox.visible), state(b));
        await settled();
        check('the window on the second screen stays put', rect(c) === there && c.get_monitor() === second() && c.showing_on_its_workspace(), rect(c));
        await clickMaximize(b);
        check('restore: back on the desktop', await until(() => at(b) === 0 && active() === 0 && barShown()), state(b));
        await settled();

        await clickMaximize(b);
        await until(() => at(b) === 1 && fills());
        await settled();
        b.move_to_monitor(second());
        check('sent to the second screen: the first one goes back to its desktop',
            await until(() => b.get_monitor() === second() && active() === 0 && barShown() && manager.n_workspaces === 2), state(b));
    },

    // With Zorin's taskbar, which moves the bar to the bottom.
    async taskbar() {
        const [, b] = await openAll('test.Alpha', 'test.Beta');
        await focus(b);
        const bars = () => Main.layoutManager._trackedActors.filter(d => d.affectsStruts && d.trackFullscreen).map(d => d.actor);
        await shot('desktop');
        check('the taskbar is there', bars().some(bar => bar.visible && bar.get_transformed_position()[1] > 800));
        await clickMaximize(b);
        check('whole screen, no bars', await until(() => at(b) === 1 && rect(b) === FULL && bars().every(bar => !bar.visible)),
            `${state(b)} ${bars().map(bar => bar.visible)}`);
        await settled();
        await shot('fullscreen');
        await moveTo(640, 895);
        await push(0, 12);
        check('pushing the bottom edge shows it', await until(() => bars().some(bar => bar.visible), 1000));
        await settled();
        await shot('revealed');
        await moveTo(640, 400);
        check('hides once the pointer leaves', await until(() => bars().every(bar => !bar.visible), 2000));
        await clickMaximize(b);
        check('restore: the taskbar is back', await until(() => at(b) === 0 && bars().some(bar => bar.visible)), state(b));
    },
};

async function run() {
    Main.messageTray.bannerBlocked = true;
    mouse = seat.create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
    keys = seat.create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
    await sleep(1500);
    Main.overview.hide();
    await sleep(500);
    check('extension loads', mine()?.state === 1, `${mine()?.state} ${mine()?.error}`);
    await scenarios[SCENARIO]();
    Main.extensionManager.disableExtension(UUID);
    check('disables cleanly', await until(() => mine().state === 2), `${mine().state} ${mine().error}`);
    console.log(failed ? `MLF FAILED ${failed}` : 'MLF PASSED');
}

export default class Driver extends Extension {
    enable() {
        run().catch(e => console.log(`MLF FAILED ${e}\n${e.stack}`)).finally(() => global.context.terminate());
    }

    disable() {}
}
