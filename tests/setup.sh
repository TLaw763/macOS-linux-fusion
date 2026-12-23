#!/usr/bin/env bash
# Fetches what the tests need into ~/.cache/macos-linux-fusion, without installing
# anything: a C compiler, QEMU, a kernel, keyd's source and a Linux Mint 27 desktop.
#
#   bash tests/setup.sh [tools] [keyd] [mint]     all three by default, side by side
set -euo pipefail
CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/macos-linux-fusion"
MINT_KEY=302F0738F465C1535761F965A6616109451BBBF2
mkdir -p "$CACHE"
cd "$CACHE"

tools() {
  [[ ! -e tools/ready ]] || return 0
  local wanted
  mkdir -p tools/debs
  wanted=$(apt-get -s --no-install-recommends install gcc libc6-dev qemu-system-x86 busybox-static \
    python3-evdev shellcheck "linux-image-$(uname -r)" | awk '/^Inst/{print $2}')
  # shellcheck disable=SC2086
  (cd tools/debs && printf '%s\n' $wanted "linux-image-$(uname -r)" | sort -u | xargs -P 6 -n 8 apt-get download -qq)
  for deb in tools/debs/*.deb; do dpkg -x "$deb" tools; done
  rm -r tools/debs
  local t="$CACHE/tools" gcc=lib/gcc/x86_64-linux-gnu/13
  cat > tools/cc <<SH
#!/bin/bash
export LD_LIBRARY_PATH=$t/usr/lib/x86_64-linux-gnu
exec $t/usr/bin/x86_64-linux-gnu-gcc-13 -B/usr/libexec/gcc/x86_64-linux-gnu/13/ \\
  -B$t/usr/libexec/gcc/x86_64-linux-gnu/13/ -B$t/usr/$gcc/ -B$t/binutils/ "\$@"
SH
  mkdir -p tools/binutils
  ln -sf ../usr/bin/x86_64-linux-gnu-ld.bfd tools/binutils/ld
  ln -sf ../usr/bin/x86_64-linux-gnu-as tools/binutils/as
  cat > tools/qemu <<SH
#!/bin/bash
export LD_LIBRARY_PATH=$t/usr/lib/x86_64-linux-gnu
exec $t/usr/bin/qemu-system-x86_64 -L $t/usr/share/qemu -L $t/usr/share/seabios -L $t/usr/lib/ipxe/qemu "\$@"
SH
  chmod +x tools/cc tools/qemu
  touch tools/ready
  echo "tools ready"
}

keyd() {
  local v
  for v in 2.5.0 2.6.0; do
    [[ ! -e "keyd-$v" ]] || continue
    curl -fsSL "https://github.com/rvaiya/keyd/archive/refs/tags/v$v.tar.gz" | tar xz
  done
  echo "keyd ready"
}

# An Ubuntu 26.04 base plus the packages that turn it into a small Mint 27.
mint() {
  [[ ! -e mint/ready ]] || return 0
  mkdir -p mint/debs mint/apt/{lists/partial,cache/archives/partial}
  local base=http://cdimage.ubuntu.com/ubuntu-base/releases/26.04/release file=ubuntu-base-26.04-base-amd64.tar.gz a="$CACHE/mint/apt"
  curl -fsS -o mint/base.tar.gz "$base/$file"
  (cd mint && curl -fsS "$base/SHA256SUMS" | sed -n "s/\*$file\$/base.tar.gz/p" | sha256sum -c --quiet)
  tar xzf mint/base.tar.gz -C mint/apt --wildcards '*var/lib/dpkg/status' '*usr/share/keyrings/ubuntu-archive-keyring.gpg'
  curl -fsS "https://keyserver.ubuntu.com/pks/lookup?op=get&options=mr&search=0x$MINT_KEY" -o mint/apt/mint.asc
  gpg -q --batch --show-keys --with-colons mint/apt/mint.asc | grep -q "^fpr:*$MINT_KEY:"
  cat > mint/apt/sources.list <<LIST
deb [signed-by=$a/usr/share/keyrings/ubuntu-archive-keyring.gpg] http://archive.ubuntu.com/ubuntu resolute main universe
deb [signed-by=$a/mint.asc] http://packages.linuxmint.com adrien main upstream import backport
LIST
  printf 'Package: *\nPin: release o=linuxmint\nPin-Priority: 700\n' > mint/apt/preferences
  cat > mint/apt/apt.conf <<CONF
Dir::State "$a"; Dir::State::lists "$a/lists"; Dir::State::status "$a/var/lib/dpkg/status"; Dir::Cache "$a/cache";
Dir::Etc::sourcelist "$a/sources.list"; Dir::Etc::sourceparts "/dev/null"; Dir::Etc::preferences "$a/preferences";
Dir::Etc::preferencesparts "/dev/null"; Dir::Etc::parts "/dev/null"; Acquire::Languages "none"; Debug::NoLocking "true";
CONF
  export APT_CONFIG="$a/apt.conf"
  apt-get update -qq
  apt-get install --print-uris -qq -y --no-install-recommends \
    systemd-sysv udev dbus dbus-user-session polkitd python3-gi python3-evdev keyd kmod sudo libpam-systemd \
    libglib2.0-bin cinnamon cinnamon-session nemo nemo-python gnome-terminal xserver-xorg-core \
    xserver-xorg-input-libinput xinit libgl1-mesa-dri x11-utils dconf-gsettings-backend \
    fonts-dejavu-core adwaita-icon-theme imagemagick > mint/uris
  awk -F"'" '{print $2}' mint/uris | (cd mint/debs && xargs -P 8 -n 10 curl -fsS --retry 3 --remote-name-all)
  # Checked against the signed package lists here, because curl fetched the files, not apt.
  apt-cache dumpavail | awk '/^Filename:/{f=$2; sub(".*/","",f)} /^SHA256:/{h=$2} /^$/{print h "  " f}' > mint/sums
  (cd mint/debs && printf '%s\n' *.deb) | awk 'NR==FNR{sum[$2]=$1; next}
    {n=$1; gsub("%2b","+",n); gsub("%7e","~",n); print sum[n] "  " $1}' mint/sums - > mint/wanted
  [[ $(wc -l < mint/wanted) == $(wc -l < mint/uris) ]]
  (cd mint/debs && sha256sum -c --strict --quiet ../wanted)
  touch mint/ready
  echo "mint ready ($(du -sh mint/debs | cut -f1))"
}

what=("$@")
[[ $# -gt 0 ]] || what=(tools keyd mint)
pids=()
for w in "${what[@]}"; do "$w" & pids+=($!); done
for p in "${pids[@]}"; do wait "$p"; done
