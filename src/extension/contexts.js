// Which kind of app a window belongs to. The names match CONTEXTS in mlf_keymap.py.
const RULES = [
    ['terminal', /^(gnome-terminal|org\.gnome\.(terminal|console|ptyxis)|kgx|kitty|alacritty|foot(?![a-z])|xterm|konsole|org\.kde\.konsole|tilix|com\.gexperts\.tilix|terminator|ghostty|com\.mitchellh\.ghostty|org\.wezfurlong\.wezterm|xfce4-terminal|warp(?![a-z])|dev\.warp)/],
    ['files', /^(org\.gnome\.nautilus|nautilus|nemo|thunar|org\.kde\.dolphin)/],
    ['browser', /^(brave|google-chrome|chrome-|chromium|org\.chromium|firefox|org\.mozilla|librewolf|zen(?![a-z])|vivaldi|microsoft-edge|msedge|opera(?![a-z])|epiphany|org\.gnome\.epiphany)/],
    // Editors and other apps with a built-in terminal.
    ['editor', /^(code(?![a-z])|codium|vscodium|cursor|windsurf|dev\.zed|zed(?![a-z])|jetbrains-|sublime_text|emacs|com\.t3tools\.t3code|t3code)/],
    // Games, virtual machines and remote desktops get the keys as printed.
    ['passthrough', /^(steam_app_|gamescope|virt-manager|virt-viewer|remote-viewer|org\.gnome\.(boxes|connections)|virtualbox|vmware|qemu|org\.remmina|remmina|rustdesk|com\.moonlight|moonlight|parsec)/],
];

/** overrides: {window class: context}, from ~/.config/macos-linux-fusion/apps.json */
export function contextFor(wmClass, overrides = {}) {
    const cls = (wmClass ?? '').toLowerCase();
    if (Object.hasOwn(overrides, cls))
        return overrides[cls];
    return RULES.find(([, pattern]) => pattern.test(cls))?.[0] ?? 'default';
}
