/**
 * Which kind of app a window belongs to: a name from CONTEXTS in mlf_keymap.py.
 * rules: src/apps.json, {context: pattern}, first match wins.
 * overrides: {window class: context}, from ~/.config/macos-linux-fusion/apps.json
 * The Cinnamon applet has its own copy, because it can't import modules like this one.
 */
export function contextFor(wmClass, rules, overrides = {}) {
    const cls = (wmClass ?? '').toLowerCase();
    if (Object.hasOwn(overrides, cls))
        return overrides[cls];
    return Object.keys(rules).find(context => new RegExp(rules[context]).test(cls)) ?? 'default';
}
