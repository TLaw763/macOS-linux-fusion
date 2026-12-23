import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {QuickMenuToggle, SystemIndicator} from 'resource:///org/gnome/shell/ui/quickSettings.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

import {contextFor} from './contexts.js';
import {connectToService, errorText} from './service.js';

const ModeToggle = GObject.registerClass(
class ModeToggle extends QuickMenuToggle {
    constructor(openPreferences) {
        super({title: 'macOS Keys', iconName: 'input-keyboard-symbolic', toggleMode: false});
        this.menu.setHeader('input-keyboard-symbolic', 'macOS Keyboard', 'Command key shortcuts');
        this.menu.addAction('Keyboard Settings', openPreferences);
    }
});

export default class MacKeyboardExtension extends Extension {
    enable() {
        this._cancellable = new Gio.Cancellable();
        this._context = null;
        this._overrides = {};
        this._rules = this._readJSON(this.dir.get_child('apps.json'));

        this._indicator = new SystemIndicator();
        this._toggle = new ModeToggle(() => this.openPreferences());
        this._toggle.connect('clicked', () => this._setEnabled(!this._toggle.checked));
        this._indicator.quickSettingsItems.push(this._toggle);
        Main.panel.statusArea.quickSettings.addExternalIndicator(this._indicator);

        this._overridesFile = Gio.File.new_for_path(
            GLib.build_filenamev([GLib.get_user_config_dir(), 'macos-linux-fusion', 'apps.json']));
        this._overridesMonitor = this._overridesFile.monitor_file(Gio.FileMonitorFlags.NONE, null);
        this._overridesMonitor.connect('changed', () => this._loadOverrides());
        this._loadOverrides();

        global.display.connectObject('notify::focus-window', () => this._syncContext(), this);
        this._connect();
    }

    disable() {
        // Also runs when the screen locks: the password field gets the general shortcuts.
        global.display.disconnectObject(this);
        this._cancellable.cancel();
        this._cancellable = null;
        if (this._proxy) {
            this._proxy.disconnectSignal(this._changedId);
            this._proxy.disconnect(this._ownerId);
            this._proxy.SetContextRemote('default', () => {});
            this._proxy = null;
        }
        this._overridesMonitor.cancel();
        this._overridesMonitor = null;
        this._indicator.quickSettingsItems.forEach(item => item.destroy());
        this._indicator.destroy();
        this._indicator = this._toggle = null;
    }

    async _connect() {
        const cancellable = this._cancellable;
        try {
            const proxy = await connectToService(cancellable);
            if (cancellable.is_cancelled())
                return;
            this._proxy = proxy;
            this._changedId = proxy.connectSignal('Changed', () => this._syncState());
            // The service restarted, so it no longer knows which app is focused.
            this._ownerId = proxy.connect('notify::g-name-owner', () => {
                this._context = null;
                this._syncContext();
                this._syncState();
            });
            this._syncContext();
            this._syncState();
        } catch (e) {
            if (!cancellable.is_cancelled())
                console.error(`macOS Keyboard: ${errorText(e)}`);
        }
    }

    async _syncState() {
        const cancellable = this._cancellable;
        let checked = false, subtitle = null;
        try {
            [checked] = await this._proxy.GetStateAsync(cancellable);
        } catch (e) {
            subtitle = 'Not available';
            if (!cancellable.is_cancelled())
                console.error(`macOS Keyboard: ${errorText(e)}`);
        }
        if (!cancellable.is_cancelled())
            this._toggle.set({checked, subtitle});
    }

    async _setEnabled(enabled) {
        try {
            await this._proxy.SetEnabledAsync(enabled);
        } catch (e) {
            Main.notifyError('macOS Keyboard', errorText(e));
        }
    }

    _syncContext() {
        const context = contextFor(global.display.focus_window?.get_wm_class(), this._rules, this._overrides);
        if (!this._proxy || context === this._context)
            return;
        this._context = context;
        this._proxy.SetContextRemote(context, (_result, error) => {
            if (error) {
                this._context = null;       // try again on the next focus change
                console.error(`macOS Keyboard: ${errorText(error)}`);
            }
        });
    }

    _readJSON(file) {
        const [, bytes] = file.load_contents(null);
        return JSON.parse(new TextDecoder().decode(bytes));
    }

    _loadOverrides() {
        this._overrides = {};
        try {
            const entries = Object.entries(this._readJSON(this._overridesFile));
            this._overrides = Object.fromEntries(entries.map(([cls, ctx]) => [cls.toLowerCase(), ctx]));
        } catch (e) {
            if (!e.matches?.(Gio.IOErrorEnum, Gio.IOErrorEnum.NOT_FOUND))
                console.error(`macOS Keyboard: ${this._overridesFile.get_path()}: ${e.message}`);
        }
        this._syncContext();
    }
}
