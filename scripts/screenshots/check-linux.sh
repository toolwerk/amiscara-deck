#!/bin/sh
# Reports what the screenshot run can do on this Linux runner. Changes
# nothing: no install, no setting, no image leaves the machine. Names no
# user, no machine and no version: the report is public.
#   scripts/screenshots/check-linux.sh <report file>
set -u
report=$1
say() { echo "$*" | tee -a "$report"; }
user=$(id -un)
say "gnome-shell: $(command -v gnome-shell >/dev/null && echo yes || echo missing)"
found=
for s in $(loginctl list-sessions --no-legend 2>/dev/null | awk '{print $1}'); do
    info=$(loginctl show-session "$s" -p Name -p Type -p Desktop 2>/dev/null | tr '\n' ' ')
    case $info in
        *"Name=$user "*Type=wayland*|*"Name=$user "*Type=x11*) found=yes ;;
    esac
done
say "graphical session of the runner user: ${found:-none}"
for t in gnome-screenshot gdbus xdotool ydotool import grim dpkg-deb; do
    say "tool $t: $(command -v $t >/dev/null && echo yes || echo missing)"
done
say "sudo without password: $(sudo -n true 2>/dev/null && echo yes || echo no)"
say "existing data: $([ -e "$HOME/.local/share/amiscara-deck" ] && echo yes || echo no)"
say "existing desktop file: $(ls "$HOME"/.local/share/applications/*amiscara* /usr/share/applications/*amiscara* >/dev/null 2>&1 && echo yes || echo no)"
