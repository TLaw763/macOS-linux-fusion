// gjs -m tests/test_contexts.js
import GLib from 'gi://GLib';
import {exit, programPath} from 'system';

import {contextFor} from '../src/extension/contexts.js';

const root = GLib.path_get_dirname(GLib.path_get_dirname(programPath));
const rules = JSON.parse(new TextDecoder().decode(GLib.file_get_contents(`${root}/src/apps.json`)[1]));

const cases = {
    'gnome-terminal-server': 'terminal', 'org.gnome.Terminal': 'terminal', 'kitty': 'terminal',
    'org.gnome.Nautilus': 'files', 'brave-origin': 'browser', 'firefox': 'browser',
    'com.t3tools.T3Code': 'editor', 'Code': 'editor', 'Nemo': 'files', 'nemo-desktop': 'files', 'steam_app_1234': 'passthrough',
    'steam': 'default', 'org.gnome.TextEditor': 'default', 'zenity': 'default', 'codeblocks': 'default', 'zen': 'browser', 'constructor': 'default',
};
let failed = 0;
const expect = (got, want, what) => {
    if (got !== want) {
        failed++;
        printerr(`${what}: got ${got}, want ${want}`);
    }
};
for (const [cls, want] of Object.entries(cases))
    expect(contextFor(cls, rules), want, cls);
expect(contextFor(null, rules), 'default', 'no window');
expect(contextFor('Kitty', rules, {kitty: 'default'}), 'default', 'override');
print(failed ? `${failed} failed` : 'contexts: all passed');
if (failed)
    exit(1);
