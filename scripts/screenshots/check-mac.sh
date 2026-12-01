#!/bin/sh
# Reports what the screenshot run can do on this Mac runner. Changes nothing:
# the test screenshot stays in a temporary folder and is deleted. Names no
# user, no machine and no version: the report is public.
#   scripts/screenshots/check-mac.sh <report file>
set -u
report=$1
say() { echo "$*" | tee -a "$report"; }
say "console: $([ "$(stat -f%Su /dev/console)" = "$(id -un)" ] && echo "runner user logged in" || echo "runner user not logged in")"
tmp=$(mktemp -d)
if screencapture -x "$tmp/test.png" 2>/dev/null && [ -s "$tmp/test.png" ]; then
    # Without the permission macOS returns only the desktop picture without windows.
    say "screencapture: ok"
else
    say "screencapture: failed"
fi
rm -rf "$tmp"
say "appearance (System Events): $(osascript -e 'tell application "System Events" to tell appearance preferences to get dark mode' 2>&1)"
say "Finder scripting: $(osascript -e 'tell application "Finder" to get name of startup disk' >/dev/null 2>&1 && echo ok || echo failed)"
say "existing app in /Applications: $([ -e /Applications/AmiscaraDeck.app ] && echo yes || echo no)"
