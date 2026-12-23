"""Everything below the desktop: installer, service, keyd, polkit. Runs as root in the VM, see run.sh."""
import os
import pathlib
import sys
import time

from common import REPO, USER, as_user_at_screen, board, check, grabbed, run, sh, typed


def snapshot():
    paths = [*pathlib.Path("/etc/keyd").glob("*"), *pathlib.Path("/etc/systemd/system/keyd.service.d").glob("*")]
    return {str(p): p.read_text() for p in paths}


def main():
    print(next(l for l in open("/etc/os-release") if l.startswith("PRETTY_NAME")).strip(),
          sh("keyd.rvaiya", "--version").stdout.strip(), "Python", sys.version.split()[0], flush=True)
    if pathlib.Path("/etc/keyd/mlf-mac.conf").exists():
        print("this machine already has it: removing it from the copy first", flush=True)
        check("removing the existing installation", sh("bash", str(REPO / "install.sh"), "--root-uninstall").returncode, 0)
    before = snapshot()
    print("starting from:", ", ".join(before), flush=True)
    apple = board("Apple Internal Keyboard", 0x05AC, 0x0274)
    trackpad = board("Fake Trackpad", 0x05AC, 0x0274, mouse=True)

    done = sh("bash", str(REPO / "install.sh"), "--root-install")
    print(done.stdout + done.stderr, flush=True)
    check("installer succeeds", done.returncode, 0)
    check("only our keyd config is left", sorted(os.listdir("/etc/keyd")), ["mlf-mac.conf"])

    check("Apple: Cmd+C", typed(apple, "leftmeta+c"), "C-c")
    check("Apple: Cmd+Tab", typed(apple, "leftmeta+tab"), "M-tab")
    check("Apple: Option+Left", typed(apple, "leftalt+left"), "C-left")
    check("trackpad sharing the keyboard's id is left alone", grabbed("Fake Trackpad"), False)

    magic = board("Magic Keyboard", 0x004C, 0x0267)
    check("Magic Keyboard works when it connects", typed(magic, "leftmeta+v"), "C-v")
    pc = board("Generic PC Keyboard", 0x1234, 0x5678)
    check("PC keyboard: Windows key is Command by default", typed(pc, "leftmeta+c"), "C-c")

    check("mlf layout pc", sh("mlf", "layout", "1234:5678", "pc").returncode, 0)
    time.sleep(0.5)
    check("PC keyboard set to pc: Alt+C copies", typed(pc, "leftalt+c"), "C-c")
    check("... and Win+Left moves by word", typed(pc, "leftmeta+left"), "C-left")
    check("... while the Apple keyboard keeps its layout", typed(apple, "leftmeta+c"), "C-c")

    denied = sh("runuser", "-u", USER, "--", "mlf", "off")
    check("a user who isn't at the screen is refused", (denied.returncode, "Not allowed" in denied.stderr), (1, True))
    allowed = as_user_at_screen("/usr/bin/gdbus", "call", "--system", "-d", "org.macoslinuxfusion.Keyboard1",
                                "-o", "/org/macoslinuxfusion/Keyboard1",
                                "-m", "org.macoslinuxfusion.Keyboard1.SetContext", "terminal")
    check("the user at the screen may set the app context", (allowed.returncode, allowed.stderr.strip()), (0, ""))
    check("terminal: Cmd+C copies", typed(apple, "leftmeta+c"), "C-S-c")
    check("terminal: Ctrl+C interrupts", typed(apple, "leftctrl+c"), "C-c")
    check("terminal: PC keyboard too", typed(pc, "leftalt+c"), "C-S-c")

    check("mlf layout off", sh("mlf", "layout", "1234:5678", "off").returncode, 0)
    time.sleep(0.5)
    check("a keyboard set to off is not touched", grabbed("Generic PC Keyboard"), False)

    before_off = sh("systemctl", "show", "-p", "MainPID", "keyd").stdout
    check("mlf off", as_user_at_screen("/usr/local/bin/mlf", "off").returncode, 0)
    time.sleep(0.5)
    check("mode off releases every keyboard", [grabbed("Apple Internal Keyboard"), grabbed("Magic Keyboard")],
          [False, False])
    check("mlf on", sh("mlf", "on").returncode, 0)
    time.sleep(0.5)
    check("mode on again works", typed(magic, "leftmeta+c"), "C-S-c")
    check("keyd never restarted meanwhile", sh("systemctl", "show", "-p", "MainPID", "keyd").stdout, before_off)

    sh("systemctl", "restart", "keyd", "mlf-keyboardd")
    time.sleep(1.5)
    check("settings survive a restart", (typed(apple, "leftmeta+c"), grabbed("Generic PC Keyboard")), ("C-c", False))
    print(sh("mlf", "doctor").stdout, flush=True)
    check("doctor is happy", sh("mlf", "doctor").returncode, 0)

    again = sh("bash", str(REPO / "install.sh"), "--root-install")
    check("installing again keeps settings", (again.returncode, "left alone" in sh("mlf", "status").stdout), (0, True))

    gone = sh("bash", str(REPO / "install.sh"), "--root-uninstall")
    check("uninstaller succeeds", gone.returncode, 0)
    check("the previous setup is back exactly", snapshot(), before)
    time.sleep(1)
    check("and works", typed(apple, "leftmeta+c"), "C-c")


def logs():
    print(sh("journalctl", "-b", "-u", "keyd", "-u", "mlf-keyboardd", "-u", "polkit", "--no-pager", "-n", "60").stdout)


run(main, logs)
