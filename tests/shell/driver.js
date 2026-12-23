import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Shell from 'gi://Shell';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const sleep = ms => new Promise(r => GLib.timeout_add(GLib.PRIORITY_DEFAULT, ms, () => (r(), GLib.SOURCE_REMOVE)));
const read = name => new TextDecoder().decode(GLib.file_get_contents(GLib.getenv(name))[1]);
let failed = 0;
const check = (what, ok, detail = '') => {
    failed += !ok;
    console.log(`MLF ${ok ? 'ok  ' : 'FAIL'} ${what} ${ok ? '' : detail}`);
};

async function until(test, ms = 5000) {
    for (let t = 0; t < ms; t += 100) {
        if (test())
            return true;
        await sleep(100);
    }
    return false;
}

// The whole screen, or only the focused window.
async function shot(name, windowOnly = false) {
    const stream = Gio.File.new_for_path(`${GLib.getenv('MLF_OUT')}/${name}.png`)
        .replace(null, false, Gio.FileCreateFlags.NONE, null);
    const camera = new Shell.Screenshot();
    if (windowOnly) {
        const {x, y, width, height} = global.display.focus_window.get_frame_rect();
        await new Promise(r => camera.screenshot_area(x, y, width, height, stream, (o, res) => (o.screenshot_area_finish(res), r())));
    } else {
        await new Promise(r => camera.screenshot(false, stream, (o, res) => (o.screenshot_finish(res), r())));
    }
    stream.close(null);
}

// What the keyboard mode sends, as Linux key codes: held keys first, then the key.
const KEY = {ctrl: 29, shift: 42, alt: 56, altgr: 100, meta: 125, tab: 15, grave: 41, print: 99, f3: 61, f11: 87,
    esc: 1, a: 30, d: 32, e: 18, g: 34, h: 35};
const keyboard = Clutter.get_default_backend().get_default_seat()
    .create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
async function press(...names) {
    const send = async (name, state) => {
        keyboard.notify_key(GLib.get_monotonic_time(), KEY[name], state);
        await sleep(20);
    };
    for (const name of names)
        await send(name, Clutter.KeyState.PRESSED);
    for (const name of names.reverse())
        await send(name, Clutter.KeyState.RELEASED);
}

async function shortcuts() {
    const focused = () => global.display.focus_window;
    const wins = [];
    for (const app of ['test.one', 'test.two', 'test.two']) {
        const before = focused();
        wins.push(openWindow(app));
        await until(() => focused() && focused() !== before && focused().get_wm_class() === app);
    }
    const second = focused();
    await press('alt', 'grave');
    check('⌘` switches between windows of one app', await until(() => focused() !== second && focused()?.get_wm_class() === 'test.two'),
        focused()?.get_wm_class());
    await press('meta', 'tab');
    check('⌘Tab switches app', await until(() => focused()?.get_wm_class() === 'test.one'), focused()?.get_wm_class());

    await press('altgr', 'g');
    await press('altgr', 'e');
    await press('e');
    const typed = () => {
        try {
            return read('MLF_TYPED');
        } catch {
            return '';
        }
    };
    check('⌥G and ⌥E E type © é', await until(() => typed() === '©é'), typed());

    await press('meta', 'f11');
    check('⌃⌘F is full screen', await until(() => focused().is_fullscreen()));
    await press('meta', 'f11');
    check('and back', await until(() => !focused().is_fullscreen()));
    for (const [name, keys, open, close] of [
        ['⌘Space opens the overview', ['meta'], () => Main.overview.visible, ['meta']],
        ['⌃↑ and F3 do too', ['meta', 'f3'], () => Main.overview.visible, ['meta', 'f3']],
        ['F4 opens the app grid', ['meta', 'a'], () => Main.overview.dash.showAppsButton.checked, ['meta']],
        ['⇧⌘4 opens the screenshot tool', ['meta', 'shift', 'print'], () => Main.screenshotUI.visible, ['esc']],
    ]) {
        await press(...keys);
        check(name, await until(open));
        await sleep(400);
        await press(...close);
        check('and it closes', await until(() => !Main.overview.visible && !Main.screenshotUI.visible));
        await sleep(300);
    }
    const saved = () => GLib.spawn_command_line_sync(`find ${GLib.get_home_dir()} -name "*creenshot*.png"`)[1].length > 0;
    await press('meta', 'print');
    check('⇧⌘3 saves a screenshot', await until(saved));
    await press('ctrl', 'shift', 'esc');
    check('⌥⌘Esc opens the system monitor',
        await until(() => GLib.file_test(`${GLib.get_home_dir()}/monitor`, GLib.FileTest.EXISTS)));
    const last = focused();
    await press('meta', 'h');
    check('⌘H minimises', await until(() => last.minimized));
    await press('meta', 'd');
    check('⌘F3 shows the desktop', await until(() => !focused()), focused()?.get_wm_class());
    wins.forEach(win => win.force_exit());
}

// A bare window with the app id of the program it stands in for, and a text field.
function openWindow(appId) {
    const code = `import gi; gi.require_version("Gtk","4.0")
from gi.repository import Gio, Gtk
a=Gtk.Application(application_id="${appId}", flags=Gio.ApplicationFlags.NON_UNIQUE)
def show(a):
    t=Gtk.TextView(); b=t.get_buffer()
    b.connect("changed",lambda *_:open("${GLib.getenv('MLF_TYPED')}","w").write(b.get_property("text")))
    Gtk.ApplicationWindow(application=a,title="${appId}",default_width=400,default_height=300,child=t).present()
a.connect("activate",show); a.run()`;
    return Gio.Subprocess.new(['python3', '-c', code], Gio.SubprocessFlags.NONE);
}

async function run() {
    Main.messageTray.bannerBlocked = true;
    await sleep(1500);
    Main.overview.hide();
    const mine = Main.extensionManager.lookup('macos-linux-fusion@tlaw763');
    check('extension loads', mine?.state === 1, `${mine?.state} ${mine?.error}`);
    const toggle = mine.stateObj._toggle;
    check('switch shows the mode is on', await until(() => toggle.checked));

    if (GLib.getenv('MLF_PART') === 'keys') {
        await shortcuts();
        console.log(failed ? `MLF FAILED ${failed}` : 'MLF PASSED');
        return;
    }

    const lastBind = () => read('MLF_KEYD_LOG').trim().split('\n').at(-1);
    for (const [app, want] of [['org.gnome.Terminal', 'meta = layer(tcmd)'], ['org.gnome.Nautilus', 'cmd.up = A-up'],
        ['org.gnome.Calculator', null]]) {
        const win = openWindow(app);
        await until(() => global.display.focus_window?.get_wm_class() === app);
        const ok = await until(() => want ? lastBind().includes(want) : lastBind() === 'bind reset');
        check(`focusing ${app} switches shortcuts`, ok, `${global.display.focus_window?.get_wm_class()}: ${lastBind()}`);
        win.force_exit();
        await sleep(300);
    }

    const qs = Main.panel.statusArea.quickSettings;
    qs.menu.open();
    await sleep(700);
    await shot('quick-settings');
    toggle.emit('clicked', 0);
    check('switch turns the mode off', await until(() => !toggle.checked && read('MLF_STATE').includes('"enabled": false')));
    toggle.emit('clicked', 0);
    check('and on again', await until(() => toggle.checked));
    qs.menu.close();

    mine.stateObj.openPreferences();
    check('settings window opens', await until(() => global.display.focus_window?.title?.includes('macOS'), 15000),
        `${global.display.focus_window?.title}`);
    await sleep(1500);
    await shot('settings', true);

    Main.extensionManager.disableExtension('macos-linux-fusion@tlaw763');
    check('disables cleanly', await until(() => mine.state === 2), `${mine.state} ${mine.error}`);
    console.log(failed ? `MLF FAILED ${failed}` : 'MLF PASSED');
}

export default class Driver extends Extension {
    enable() {
        run().catch(e => console.log(`MLF FAILED ${e}\n${e.stack}`)).finally(() => global.context.terminate());
    }

    disable() {}
}
