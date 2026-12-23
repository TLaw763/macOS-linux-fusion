#!/usr/bin/env bash
# Boots a throwaway copy of this machine in QEMU, runs the real installer in it and
# types on fake keyboards. The host's files are mounted read-only; every change in
# the VM goes to memory and is gone when it stops.
#
#   KERNEL=/path/to/vmlinuz bash tests/vm/run.sh     (/boot/vmlinuz is root-only on Ubuntu)
#
# To test another release instead of this machine, set BASE to a folder with an Ubuntu
# base image as base.tar.gz and, in debs/, the packages it lacks (systemd-sysv, udev, dbus,
# polkitd, sudo, kmod, libpam-systemd, libglib2.0-bin, python3-gi, python3-evdev, keyd).
#
# Needs qemu-system-x86, busybox-static, zstd, python3-evdev and /dev/kvm. QEMU and
# QEMU_ARGS can point at an unpacked copy; EVDEV at a folder holding the evdev module.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KERNEL="${KERNEL:-/boot/vmlinuz}"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

release="$(uname -r)"
mkdir -p "$WORK/root"/{bin,mod,proc,sys,dev,lower,rw,new}
cp "$(command -v busybox)" "$WORK/root/bin/busybox"
order=()
for m in 9p overlay 9pnet_virtio; do
  while read -r _ path; do
    [[ "$path" == *.ko.zst ]] || continue
    name="$(basename "$path" .zst)"
    [[ -e "$WORK/root/mod/$name" ]] && continue
    zstd -dq "$path" -o "$WORK/root/mod/$name"
    order+=("$name")
  done < <(/sbin/modprobe -S "$release" --show-depends "$m")
done

cat > "$WORK/root/init" <<INIT
#!/bin/busybox sh
b=/bin/busybox
\$b mount -t proc proc /proc; \$b mount -t sysfs sys /sys; \$b mount -t devtmpfs dev /dev
for m in ${order[*]}; do \$b insmod /mod/\$m; done
\$b mount -t 9p -o trans=virtio,version=9p2000.L,ro,msize=512000,cache=loose host /lower
\$b mount -t tmpfs tmpfs /rw; \$b mkdir -p /rw/up /rw/work
if [ -n "${BASE:-}" ]; then
  \$b mount -t tmpfs -o size=2g tmpfs /new
  \$b tar xzf "/lower${BASE:-}/base.tar.gz" -C /new
  \$b mkdir -p "/new$HERE" /new/debs /new/etc/keyd
  \$b cp -r "/lower$HERE/../../." "/new$HERE/../../"
  \$b cp "/lower${BASE:-}"/debs/*.deb /new/debs/
  \$b mount -t proc proc /new/proc; \$b mount -o bind /dev /new/dev
  \$b chroot /new /bin/sh -c 'export DEBIAN_FRONTEND=noninteractive PATH=/usr/sbin:/usr/bin:/sbin:/bin
    useradd -m $(id -un); apt-get install -y --no-install-recommends /debs/*.deb' > /new/dpkg.log 2>&1 || \$b tail -20 /new/dpkg.log
  \$b umount /new/proc /new/dev
  printf '[ids]\n*\n[meta]\nc = C-c\n' > /new/etc/keyd/default.conf      # something to set aside
else
  \$b mount -t overlay -o lowerdir=/lower,upperdir=/rw/up,workdir=/rw/work overlay /new
fi
echo > /new/etc/fstab
\$b rm -f /new/etc/shadow; echo 'root:*:1::::::' > /new/etc/shadow
echo "$(id -un):*:1::::::" >> /new/etc/shadow
# Boot empties /tmp, so an unpacked evdev has to move somewhere that stays.
[ -z "${EVDEV:-}" ] || [ -n "${BASE:-}" ] || \$b cp -r "/new${EVDEV:-}/evdev" /new/usr/lib/python3/dist-packages/
cat() { \$b cat "\$@"; }
cat > /new/etc/systemd/system/vmtest.service <<UNIT
[Unit]
After=basic.target dbus.service systemd-logind.service polkit.service keyd.service
Wants=dbus.service systemd-logind.service polkit.service keyd.service
[Service]
Type=oneshot
Environment="REPO=$HERE/../.." TEST_USER=$(id -un)
ExecStart=/usr/bin/python3 -B "$HERE/guest.py"
ExecStopPost=/usr/bin/systemctl poweroff --force --force
StandardOutput=tty
StandardError=tty
TTYPath=/dev/ttyS0
TimeoutStartSec=90
UNIT
\$b umount /proc /sys
exec \$b switch_root /new /usr/lib/systemd/systemd --unit=vmtest.service
INIT
chmod +x "$WORK/root/init"
(cd "$WORK/root" && find . | busybox cpio -o -H newc 2>/dev/null) > "$WORK/initrd"

# shellcheck disable=SC2086
timeout 150 ${QEMU:-qemu-system-x86_64} ${QEMU_ARGS:-} -enable-kvm -cpu host -smp 2 -m 3072 \
  -nographic -no-reboot -nic none -kernel "$KERNEL" -initrd "$WORK/initrd" \
  -append "console=ttyS0 panic=1 quiet loglevel=3 systemd.show_status=false systemd.mask=systemd-networkd-wait-online.service" \
  -virtfs local,path=/,mount_tag=host,security_model=none,readonly=on,multidevs=remap \
  < /dev/null | tee "$WORK/log" | tr -d '\r'
grep -q "VM TEST PASSED" "$WORK/log"
