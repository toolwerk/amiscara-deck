#!/bin/sh
# Reports what the screenshot run can do on this Mac runner. Changes nothing:
# the test screenshot stays in a temporary folder and is deleted.
#   scripts/screenshots/check-mac.sh <report file>
set -u
report=$1
say() { echo "$*" | tee -a "$report"; }
say "host: $(hostname), user: $(id -un)"
say "macOS: $(sw_vers -productVersion) ($(sw_vers -buildVersion))"
say "console user: $(stat -f%Su /dev/console)"
tmp=$(mktemp -d)
if screencapture -x "$tmp/test.png" 2>/dev/null && [ -s "$tmp/test.png" ]; then
    # Without the permission macOS returns only the desktop picture without windows.
    say "screencapture: ok, $(sips -g pixelWidth -g pixelHeight "$tmp/test.png" | awk '/pixel/{printf "%s ", $2}')"
else
    say "screencapture: failed"
fi
rm -rf "$tmp"
say "appearance (System Events): $(osascript -e 'tell application "System Events" to tell appearance preferences to get dark mode' 2>&1)"
say "Finder scripting: $(osascript -e 'tell application "Finder" to get name of startup disk' 2>&1)"
say "existing app in /Applications: $([ -e '/Applications/Amiscara Deck.app' ] && echo yes || echo no)"
