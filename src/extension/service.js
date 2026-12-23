// The system service (src/service/mlf_keyboardd.py) as seen from GJS.
import Gio from 'gi://Gio';

export const NAME = 'org.macoslinuxfusion.Keyboard1';

const Proxy = Gio.DBusProxy.makeProxyWrapper(`
<node>
  <interface name="${NAME}">
    <method name="GetState">
      <arg type="b" direction="out"/><arg type="b" direction="out"/><arg type="a(sssb)" direction="out"/>
    </method>
    <method name="SetEnabled"><arg type="b" direction="in"/></method>
    <method name="SetCtrlTextKeys"><arg type="b" direction="in"/></method>
    <method name="SetLayout"><arg type="s" direction="in"/><arg type="s" direction="in"/></method>
    <method name="SetContext"><arg type="s" direction="in"/></method>
    <signal name="Changed"/>
  </interface>
</node>`);

export function connectToService(cancellable) {
    return new Promise((resolve, reject) => {
        new Proxy(Gio.DBus.system, NAME, '/org/macoslinuxfusion/Keyboard1',
            (proxy, error) => error ? reject(error) : resolve(proxy), cancellable);
    });
}

export function errorText(error) {
    Gio.DBusError.strip_remote_error(error);
    return error.message;
}
