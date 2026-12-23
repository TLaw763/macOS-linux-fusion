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

// A bare window with the app id of the program it stands in for.
function openWindow(appId) {
    const code = `import gi; gi.require_version("Gtk","4.0")
from gi.repository import Gtk
a=Gtk.Application(application_id="${appId}")
a.connect("activate",lambda a:Gtk.ApplicationWindow(application=a,title="${appId}",default_width=400,default_height=300).present()); a.run()`;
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
