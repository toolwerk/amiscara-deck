#!/bin/sh
# Pictures for the review of a pull request: the icons as the packages of
# the desktop app carry them, the size sheet and the tray images before and
# after. Runs on a Linux runner with dpkg-deb and 7z.
#
#   scripts/screenshots/packages.sh <out dir> <before ref> <artifact dir>
#
# <artifact dir> holds the CI artifacts amiscara-deck-desktop-Linux (deb,
# AppImage) and amiscara-deck-desktop-Windows (NSIS setup). Writes:
#   paket-icons/deb/...        usr/share/icons/hicolor of the deb
#   paket-icons/appimage/...   .DirIcon and usr/share/icons of the AppImage
#   paket-icons/setup-exe/...  icons in the resources of the NSIS setup
#   paket-icons/app-exe/...    icons in the resources of the installed program
#   bogen/sheet-*.png, bogen/sheet.txt   all of them with the icons of the repo
#   tray-vorher-nachher.png, tray-waiting-vorher-nachher.png, tray.txt
set -eu
out=$(mkdir -p "$1" && cd "$1" && pwd)
before=$2
artifacts=$(cd "$3" && pwd)
root=$(cd "$(dirname "$0")/../.." && pwd)
icons=apps/deck-desktop/src-tauri/icons
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$out/paket-icons/deb" "$out/paket-icons/appimage" "$out/paket-icons/setup-exe" "$out/paket-icons/app-exe"

deb=$(find "$artifacts" -name '*.deb' | head -1)
appimage=$(find "$artifacts" -name '*.AppImage' | head -1)
setup=$(find "$artifacts" -name '*-setup.exe' -o -name '*setup*.exe' | head -1)
for f in "$deb" "$appimage" "$setup"; do
    [ -n "$f" ] || { echo "a package is missing in $artifacts" >&2; exit 1; }
done

dpkg-deb -x "$deb" "$work/deb"
cp -R "$work/deb/usr/share/icons/hicolor/." "$out/paket-icons/deb/"

chmod +x "$appimage"
(cd "$work" && "$appimage" --appimage-extract >/dev/null)
cp -L "$work/squashfs-root/.DirIcon" "$out/paket-icons/appimage/DirIcon.png"
mkdir -p "$out/paket-icons/appimage/usr-share-icons"
cp -RL "$work/squashfs-root/usr/share/icons/." "$out/paket-icons/appimage/usr-share-icons/"

7z x -tPE -y -o"$work/setup-pe" "$setup" >/dev/null
cp "$work/setup-pe/.rsrc/ICON/"* "$out/paket-icons/setup-exe/"
7z x -y -o"$work/setup-files" "$setup" >/dev/null
program=$(find "$work/setup-files" -iname 'amiscara-deck-desktop.exe' | head -1)
[ -n "$program" ] || { echo "no amiscara-deck-desktop.exe in $setup" >&2; exit 1; }
7z x -tPE -y -o"$work/app-pe" "$program" >/dev/null
cp "$work/app-pe/.rsrc/ICON/"* "$out/paket-icons/app-exe/"

mkdir -p "$work/repo"
for f in 32x32.png 128x128.png 128x128@2x.png icon.png icon.ico; do cp "$root/$icons/$f" "$work/repo/"; done
python3 "$root/scripts/screenshots/sheet.py" icons "$out/bogen" \
    "repo=$work/repo" "deb=$out/paket-icons/deb" "appimage=$out/paket-icons/appimage" \
    "setup-exe=$out/paket-icons/setup-exe" "app-exe=$out/paket-icons/app-exe"

: > "$out/tray.txt"
for t in tray tray-waiting; do
    git -C "$root" show "$before:$icons/$t.png" > "$work/$t-vorher.png"
    cp "$root/$icons/$t.png" "$work/$t-nachher.png"
    python3 "$root/scripts/screenshots/sheet.py" pair "$out/$t-vorher-nachher.png" \
        "$work/$t-vorher.png" "$work/$t-nachher.png" "$out/tray.txt"
done
cat "$out/tray.txt" "$out/bogen/sheet.txt"
