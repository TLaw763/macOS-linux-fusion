// The Cinnamon counterpart of src/extension/extension.js: tells the service which kind
// of app is focused, and puts the mode's switch in the panel.
const Applet = imports.ui.applet;
const AppletManager = imports.ui.appletManager;
const Gio = imports.gi.Gio;
const GLib = imports.gi.GLib;
const Main = imports.ui.main;
const PopupMenu = imports.ui.popupMenu;
const Util = imports.misc.util;

const NAME = 'org.macoslinuxfusion.Keyboard1';
const PATH = '/org/macoslinuxfusion/Keyboard1';
const APP_MENU_KEY = 'macos-linux-fusion-app-menu';

function readJSON(path) {
    return JSON.parse(new TextDecoder().decode(GLib.file_get_contents(path)[1]));
}

// The same as contextFor() in src/extension/contexts.js.
function contextFor(wmClass, rules, overrides) {
    const cls = (wmClass ?? '').toLowerCase();
    if (Object.hasOwn(overrides, cls))
        return overrides[cls];
    return Object.keys(rules).find(context => new RegExp(rules[context]).test(cls)) ?? 'default';
}

class MacKeyboardApplet extends Applet.IconApplet {
    constructor(metadata, orientation, panelHeight, instanceId) {
        super(orientation, panelHeight, instanceId);
        this.set_applet_icon_symbolic_name('input-keyboard');
        this.set_applet_tooltip('macOS Keyboard');

        this._menuManager = new PopupMenu.PopupMenuManager(this);
        this.menu = new Applet.AppletPopupMenu(this, orientation);
        this._menuManager.addMenu(this.menu);
        this._switch = new PopupMenu.PopupSwitchMenuItem('macOS Keys', false);
        this._switch.connect('toggled', (_item, on) => this._setEnabled(on));
        this.menu.addMenuItem(this._switch);
        this.menu.addAction('Keyboard Settings', () => Util.spawn(['mlf', 'settings']));

        this._context = null;
        this._rules = readJSON(`${metadata.path}/apps.json`);
        this._overrides = {};
        this._overridesPath = `${GLib.get_user_config_dir()}/macos-linux-fusion/apps.json`;
        this._overridesMonitor = Gio.File.new_for_path(this._overridesPath)
            .monitor_file(Gio.FileMonitorFlags.NONE, null);
        this._overridesMonitor.connect('changed', () => this._loadOverrides());
        this._loadOverrides();

        this._focusId = global.display.connect('notify::focus-window', () => this._syncContext());
        // Fires now too, and again when the service restarts and has forgotten the context.
        this._watchId = Gio.bus_watch_name(Gio.BusType.SYSTEM, NAME, Gio.BusNameWatcherFlags.AUTO_START, () => {
            this._context = null;
            this._syncContext();
            this._syncState();
        }, () => this._showState(false, false));
        this._changedId = Gio.DBus.system.signal_subscribe(null, NAME, 'Changed', PATH, null,
            Gio.DBusSignalFlags.NONE, () => this._syncState());

        // Apple's Launchpad key.
        Main.keybindingManager.addHotKeyArray(APP_MENU_KEY, ['<Super>a'], () => {
            AppletManager.getRunningInstancesForUuid('menu@cinnamon.org')[0]?.menu.toggle();
        });
    }

    on_applet_clicked() {
        this.menu.toggle();
    }

    on_applet_removed_from_panel() {
        global.display.disconnect(this._focusId);
        Gio.bus_unwatch_name(this._watchId);
        Gio.DBus.system.signal_unsubscribe(this._changedId);
        this._overridesMonitor.cancel();
        Main.keybindingManager.removeHotKey(APP_MENU_KEY);
        this._call('SetContext', new GLib.Variant('(s)', ['default']));
        this.menu.destroy();
    }

    _call(method, args, done = null) {
        Gio.DBus.system.call(NAME, PATH, NAME, method, args, null, Gio.DBusCallFlags.NONE, 60000, null, (bus, result) => {
            let reply = null, error = null;
            try {
                reply = bus.call_finish(result);
            } catch (e) {
                Gio.DBusError.strip_remote_error(e);
                global.logError(`macOS Keyboard: ${method}: ${e.message}`);
                error = e;
            }
            done?.(reply, error);
        });
    }

    _showState(available, enabled) {
        this._switch.setSensitive(available);
        this._switch.setToggleState(enabled);
        this.set_applet_tooltip(`macOS Keyboard: ${available ? enabled ? 'on' : 'off' : 'not available'}`);
    }

    _syncState() {
        this._call('GetState', null, reply => this._showState(!!reply, !!reply?.deepUnpack()[0]));
    }

    _setEnabled(on) {
        this._call('SetEnabled', new GLib.Variant('(b)', [on]), (_reply, error) => {
            if (error)
                Main.notifyError('macOS Keyboard', error.message);
            this._syncState();
        });
    }

    _syncContext() {
        const context = contextFor(global.display.focus_window?.get_wm_class(), this._rules, this._overrides);
        if (context === this._context)
            return;
        this._context = context;
        this._call('SetContext', new GLib.Variant('(s)', [context]), (_reply, error) => {
            if (error)
                this._context = null;       // try again on the next focus change
        });
    }

    _loadOverrides() {
        this._overrides = {};
        try {
            if (GLib.file_test(this._overridesPath, GLib.FileTest.EXISTS)) {
                this._overrides = Object.fromEntries(Object.entries(readJSON(this._overridesPath))
                    .map(([cls, context]) => [cls.toLowerCase(), context]));
            }
        } catch (e) {
            global.logError(`macOS Keyboard: ${this._overridesPath}: ${e.message}`);
        }
        this._syncContext();
    }
}

function main(metadata, orientation, panelHeight, instanceId) {
    return new MacKeyboardApplet(metadata, orientation, panelHeight, instanceId);
}
