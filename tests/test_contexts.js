// gjs -m tests/test_contexts.js
import {exit} from 'system';

import {contextFor} from '../src/extension/contexts.js';

const cases = {
    'gnome-terminal-server': 'terminal', 'org.gnome.Terminal': 'terminal', 'kitty': 'terminal',
    'org.gnome.Nautilus': 'files', 'brave-origin': 'browser', 'firefox': 'browser',
    'com.t3tools.T3Code': 'editor', 'Code': 'editor', 'steam_app_1234': 'passthrough',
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
    expect(contextFor(cls), want, cls);
expect(contextFor(null), 'default', 'no window');
expect(contextFor('Kitty', {kitty: 'default'}), 'default', 'override');
print(failed ? `${failed} failed` : 'contexts: all passed');
if (failed)
    exit(1);
