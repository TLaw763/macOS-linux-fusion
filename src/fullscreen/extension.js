import Meta from 'gi://Meta';
import Shell from 'gi://Shell';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension, InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';

import {Bars} from './bars.js';
import {Spaces} from './spaces.js';

const SHORTCUT = 'toggle-fullscreen';

export default class MacFullScreen extends Extension {
    enable() {
        this._injections = new InjectionManager();
        this._bars = new Bars(() => this._spaces.isSpace(global.workspace_manager.get_active_workspace()));
        this._spaces = new Spaces(() => {
            Main.layoutManager._updateRegions();
            this._bars.sync();
        });

        const {_bars: bars, _spaces: spaces} = this;
        // Every workspace reserves room for the top bar. A full-screen one doesn't, so a
        // maximised window there fills the screen while other workspaces stay as they are.
        this._injections.overrideMethod(Meta.Workspace.prototype, 'set_builtin_struts', original => function (struts) {
            original.call(this, spaces.isSpace(this) ? struts.filter(s => !bars.onPrimary(s.rect)) : struts);
        });
        this._injections.overrideMethod(Main.layoutManager, '_updateActorVisibility', original => function (data) {
            if (bars.isBar(data))
                bars.place(data.actor);
            else
                original.call(this, data);
        });
        // GNOME removes empty desktops. The one a full-screen window came from has to be there to go
        // back to, so it counts as in use for as long as the check runs.
        this._injections.overrideMethod(Main.wm._workspaceTracker, '_checkWorkspaces', original => function () {
            const kept = [...spaces.origins()].filter(ws => !ws._keepAliveId);
            kept.forEach(ws => (ws._keepAliveId = -1));
            try {
                return original.call(this);
            } finally {
                kept.forEach(ws => (ws._keepAliveId = 0));
            }
        });
        // Control+Command+F. GNOME's own version is the F11 kind, where apps hide their toolbars.
        Main.wm.setCustomKeybindingHandler(SHORTCUT, Shell.ActionMode.NORMAL, () => {
            const win = global.display.focus_window;
            if (win)
                spaces.toggle(win);
        });
        spaces.enable();
    }

    disable() {
        // Also runs when the screen locks. Spaces remembers its windows until the unlock.
        Meta.keybindings_set_custom_handler(SHORTCUT, null);
        this._spaces.disable();
        this._injections.clear();
        this._bars.destroy();
        this._bars = this._spaces = this._injections = null;
        Main.layoutManager._updateVisibility();
        Main.layoutManager._updateRegions();
    }
}
