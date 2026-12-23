import Adw from 'gi://Adw';
import Gio from 'gi://Gio';
import GObject from 'gi://GObject';
import Gtk from 'gi://Gtk';

import {ExtensionPreferences} from 'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js';

import {connectToService, errorText} from './service.js';

const LAYOUTS = [
    ['mac', 'Command or Windows key'],
    ['pc', 'Alt key'],
    ['off', "Don't change this keyboard"],
];

const SHORTCUTS = [
    ['Copy, paste, save, find…', '⌘C  ⌘V  ⌘S  ⌘F'],
    ['Switch apps, or windows of one app', '⌘Tab  ⌘`'],
    ['Search and overview', '⌘Space'],
    ['Hide, close, quit', '⌘H  ⌘W  ⌘Q'],
    ['Start or end of line', '⌘←  ⌘→'],
    ['Previous or next word', '⌥←  ⌥→'],
    ['Previous or next workspace', '⌃←  ⌃→'],
    ['Special characters: © ü é', '⌥G  ⌥U U  ⌥E E'],
    ['Screenshot, or part of the screen', '⇧⌘3  ⇧⌘4'],
    ['Force quit', '⌥⌘Esc'],
    ['Lock the screen', '⌃⌘Q'],
];

export default class MacKeyboardPreferences extends ExtensionPreferences {
    async fillPreferencesWindow(window) {
        const page = new Adw.PreferencesPage();
        window.add(page);
        window.set_default_size(620, 760);

        let proxy;
        try {
            proxy = await connectToService(null);
            await proxy.GetStateAsync();
        } catch (e) {
            const group = new Adw.PreferencesGroup();
            group.add(new Adw.ActionRow({
                title: "The keyboard service isn't running",
                subtitle: `${errorText(e)}\nRun “mlf doctor” in a terminal to find out why.`,
                useMarkup: false,
            }));
            page.add(group);
            return;
        }

        // Set while the page is being filled in, so that isn't taken for a user's change.
        let loading = false;
        const change = async (method, ...args) => {
            if (loading)
                return;
            try {
                await proxy[`${method}Async`](...args);
            } catch (e) {
                window.add_toast(new Adw.Toast({title: errorText(e), useMarkup: false}));
                refresh();
            }
        };

        const modeGroup = new Adw.PreferencesGroup();
        const mode = new Adw.SwitchRow({
            title: 'macOS mode',
            subtitle: 'Shortcuts use Command, and Control takes a secondary role',
        });
        mode.connect('notify::active', () => change('SetEnabled', mode.active));
        const ctrlText = new Adw.SwitchRow({
            title: 'Control key text editing',
            subtitle: '⌃A and ⌃E go to the start and end of a line, ⌃K deletes the rest of it. Terminals and code editors are left alone.',
        });
        ctrlText.connect('notify::active', () => change('SetCtrlTextKeys', ctrlText.active));
        mode.bind_property('active', ctrlText, 'sensitive', GObject.BindingFlags.SYNC_CREATE);
        modeGroup.add(mode);
        modeGroup.add(ctrlText);
        page.add(modeGroup);

        const keyboards = new Adw.PreferencesGroup({
            title: 'Keyboards',
            description: 'Which key acts as Command. New keyboards use the Command or Windows key. Choose Alt for a PC keyboard, so that Command sits next to the space bar.',
        });
        page.add(keyboards);

        const shortcuts = new Adw.PreferencesGroup({title: 'Shortcuts'});
        for (const [title, keys] of SHORTCUTS) {
            const row = new Adw.ActionRow({title});
            row.add_suffix(new Gtk.Label({label: keys, cssClasses: ['dim-label']}));
            shortcuts.add(row);
        }
        page.add(shortcuts);

        let rows = [];
        const refresh = async () => {
            const [enabled, ctrlTextKeys, boards] = await proxy.GetStateAsync();
            loading = true;
            mode.active = enabled;
            ctrlText.active = ctrlTextKeys;
            rows.forEach(row => keyboards.remove(row));
            rows = boards.map(([id, name, layout, connected]) => {
                const row = new Adw.ComboRow({
                    title: name,
                    subtitle: connected ? id : `${id}, not connected`,
                    useMarkup: false,
                    sensitive: enabled,
                    model: Gtk.StringList.new(LAYOUTS.map(([, label]) => label)),
                    selected: LAYOUTS.findIndex(([key]) => key === layout),
                });
                row.connect('notify::selected', () => change('SetLayout', id, LAYOUTS[row.selected][0]));
                keyboards.add(row);
                return row;
            });
            loading = false;
        };
        await refresh();

        const changed = proxy.connectSignal('Changed', refresh);
        // Keyboards come and go while the window is open.
        const input = Gio.File.new_for_path('/dev/input').monitor_directory(Gio.FileMonitorFlags.NONE, null);
        input.connect('changed', (_monitor, _file, _other, type) => {
            if (type === Gio.FileMonitorEvent.CREATED || type === Gio.FileMonitorEvent.DELETED)
                refresh();
        });
        window.connect('close-request', () => {
            proxy.disconnectSignal(changed);
            input.cancel();
            return false;
        });
    }
}
