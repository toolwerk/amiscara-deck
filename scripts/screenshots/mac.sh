#!/bin/sh
# Pictures of the Mac app icon for the review of a pull request, on the own
# Mac runner (ci-mac-01) in the logged-in session with screen recording.
#
#   scripts/screenshots/mac.sh <out dir> <before ref>
#
# 1. ictool renders of the six appearances, before (<before ref>) and after
#    (this checkout), each pair side by side, and whether they are equal:
#    mac-icon-<appearance>-vorher.png, -nachher.png, -vergleich.png,
#    mac-icon-vergleich.txt.
# 2. Finder: the built app in /Applications and its information window, in
#    light and dark mode: mac-finder-programme-hell.png, -dunkel.png,
#    mac-finder-informationen-hell.png, -dunkel.png (whole screen).
#
# Touches the machine only for the time of the run: the app goes into
# /Applications and out again, the appearance comes back to what it was. An
# app of the same name already there stops the run before anything changes.
# The app is not started.
set -eu
out=$1
before=$2
root=$(cd "$(dirname "$0")/../.." && pwd)
icon=apps/AmiscaraDeck/AmiscaraDeck/AppIcon.icon
ictool="$(xcode-select -p)/../Applications/Icon Composer.app/Contents/Executables/ictool"
app=/Applications/AmiscaraDeck.app
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT INT TERM

# 1. ictool
git -C "$root" archive "$before" "$icon" | tar -x -C "$tmp"
: > "$out/mac-icon-vergleich.txt"
for r in Default Dark ClearLight ClearDark TintedLight TintedDark; do
    for side in vorher nachher; do
        src="$root/$icon"
        [ "$side" = vorher ] && src="$tmp/$icon"
        "$ictool" "$src" --export-image --output-file "$out/mac-icon-$r-$side.png" \
            --platform macOS --rendition "$r" --width 512 --height 512 --scale 1 >/dev/null
    done
    python3 "$root/scripts/screenshots/sheet.py" pair "$out/mac-icon-$r-vergleich.png" \
        "$out/mac-icon-$r-vorher.png" "$out/mac-icon-$r-nachher.png" "$out/mac-icon-vergleich.txt"
done
cat "$out/mac-icon-vergleich.txt"

# 2. Finder
console=$(stat -f%Su /dev/console)
if [ "$console" != "$(id -un)" ]; then
    echo "The console belongs to $console, not to $(id -un): no Finder pictures without that session, nothing changed." >&2
    exit 1
fi
if [ -e "$app" ]; then
    echo "$app is there already; no Finder pictures, nothing changed." >&2
    exit 1
fi
built="$root/target/xcode-images/Build/Products/Debug/AmiscaraDeck.app"
[ -d "$built" ] || { echo "no built app at $built" >&2; exit 1; }
dark=$(osascript -e 'tell application "System Events" to tell appearance preferences to get dark mode')
cleanup() {
    osascript -e 'tell application "Finder" to close every window' >/dev/null 2>&1 || true
    osascript -e "tell application \"System Events\" to tell appearance preferences to set dark mode to $dark" >/dev/null 2>&1 || true
    rm -rf "$app" "$tmp"
}
trap cleanup EXIT INT TERM
ditto "$built" "$app"
for mode in hell dunkel; do
    value=false
    [ "$mode" = dunkel ] && value=true
    osascript -e "tell application \"System Events\" to tell appearance preferences to set dark mode to $value"
    osascript \
        -e 'tell application "Finder"' \
        -e 'close every window' \
        -e 'activate' \
        -e 'set w to make new Finder window to folder "Applications" of startup disk' \
        -e 'set current view of w to icon view' \
        -e 'set bounds of w to {100, 100, 1100, 760}' \
        -e "select (POSIX file \"$app\" as alias)" \
        -e 'end tell'
    sleep 3
    screencapture -x "$out/mac-finder-programme-$mode.png"
    osascript \
        -e 'tell application "Finder"' \
        -e "open information window of (POSIX file \"$app\" as alias)" \
        -e 'activate' \
        -e 'end tell'
    sleep 3
    screencapture -x "$out/mac-finder-informationen-$mode.png"
done
