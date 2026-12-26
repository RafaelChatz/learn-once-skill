#!/bin/bash
# Take pictures of tutorials in the real Obsidian, without installing it.
# Obsidian runs on a hidden screen, without internet and without access to the home folder.
# Linux with apt and bwrap only. First run downloads about 125 MB to a temporary folder.
#   tests/look_in_obsidian.sh PAGE.md ...      pictures: /tmp/obsidian-look/shots/
set -euo pipefail
VERSION=1.16.2 SHA=22c9fb2747ce7c960e030087cc3d6fc2a1e4402a09fdb82ec131485a348527bd
S=/tmp/obsidian-look BRAIN=${BRAIN_SCRIPT:-$(cd "$(dirname "$0")/.." && pwd)/plugins/learn-once/skills/second-brain/scripts/brain.py}
[ $# -gt 0 ] || { sed -n 2,5p "$0"; exit 1; }
mkdir -p "$S/app" "$S/deb"
if [ ! -x "$S/app/obsidian" ]; then
  curl -fsSL -o "$S/o.tgz" "https://github.com/obsidianmd/obsidian-releases/releases/download/v$VERSION/obsidian-$VERSION.tar.gz"
  echo "$SHA  $S/o.tgz" | sha256sum -c --quiet
  tar xzf "$S/o.tgz" -C "$S/app" --strip-components=1
fi
[ -x "$S/deb/x/usr/bin/Xvfb" ] || (cd "$S/deb" && apt-get download -qq xvfb libxfont2 && for d in *.deb; do dpkg-deb -x "$d" x; done)
rm -rf "$S/home" "$S/shots"; mkdir -p "$S/shots" "$S/home/vault/.obsidian" "$S/home/vault/Study" "$S/home/.config/obsidian"
echo "{\"vaults\":{\"abcdef0123456789\":{\"path\":\"$S/home/vault\",\"ts\":1,\"open\":true}},\"cli\":true,\"updateDisabled\":true}" > "$S/home/.config/obsidian/obsidian.json"
brain() { env HOME="$S/home" XDG_CONFIG_HOME="$S/home/.config" XDG_DATA_HOME="$S/home/.local/share" python3 "$BRAIN" "$@"; }
brain use obsidian "$S/home/vault/Study" >/dev/null
for page in "$@"; do brain save "$page" --apply; done
brain overview --apply >/dev/null
cat > "$S/inside.sh" <<'I'
S=/tmp/obsidian-look; mkdir -p -m 700 $S/rt /tmp/.X11-unix
$S/deb/x/usr/bin/Xvfb :99 -screen 0 1300x1700x24 -nolisten tcp -extension GLX >$S/xvfb.log 2>&1 &
sleep 1
$S/app/obsidian --no-sandbox --disable-gpu >$S/obsidian.log 2>&1 &
o() { timeout 10 $S/app/obsidian-cli "$@" 2>&1; }
for i in $(seq 20); do sleep 1; o vault | grep -q '^files' && break; done
o eval code="require('electron').remote.getCurrentWindow().setSize(1200,1650)" >/dev/null
cd $S/home/vault
find Study -name '*.md' -o -name '*.base' | while read -r f; do
  o eval code="(async()=>{const l=app.workspace.getLeaf(false);await l.openFile(app.vault.getAbstractFileByPath('$f'));if('$f'.endsWith('.md'))await l.setViewState({type:'markdown',state:{file:'$f',mode:'preview'}})})()" >/dev/null </dev/null
  sleep 1
  o dev:screenshot path="$S/shots/$(basename "$f").png" </dev/null
  case $f in *.md) for i in 1 2 3; do o eval code="(()=>{const v=app.workspace.activeLeaf.view.containerEl.querySelector('.markdown-preview-view');v.scrollTop=v.scrollHeight})()" >/dev/null </dev/null; sleep 0.5; done
    o dev:screenshot path="$S/shots/$(basename "$f") (end).png" </dev/null;; esac
done
I
timeout 90 bwrap --ro-bind / / --dev /dev --proc /proc --tmpfs /home --tmpfs /root --tmpfs /run --tmpfs /tmp --bind "$S" "$S" --unshare-net --unshare-pid --die-with-parent \
  --setenv HOME "$S/home" --setenv XDG_CONFIG_HOME "$S/home/.config" --setenv XDG_RUNTIME_DIR "$S/rt" --setenv DISPLAY :99 \
  --setenv LD_LIBRARY_PATH "$S/deb/x/usr/lib/x86_64-linux-gnu" --unsetenv WAYLAND_DISPLAY --unsetenv DBUS_SESSION_BUS_ADDRESS --unsetenv XAUTHORITY \
  bash "$S/inside.sh"
