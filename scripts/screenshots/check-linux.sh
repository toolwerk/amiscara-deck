#!/bin/sh
# Reports what the screenshot run can do on this Linux runner. Changes
# nothing: no install, no setting, no image leaves the machine.
#   scripts/screenshots/check-linux.sh <report file>
set -u
report=$1
say() { echo "$*" | tee -a "$report"; }
user=$(id -un)
say "host: $(hostname), user: $user, uid: $(id -u)"
say "os: $(. /etc/os-release 2>/dev/null; echo "${PRETTY_NAME:-unknown}")"
say "gnome-shell: $(gnome-shell --version 2>/dev/null || echo missing)"
found=
for s in $(loginctl list-sessions --no-legend 2>/dev/null | awk '{print $1}'); do
    info=$(loginctl show-session "$s" -p Name -p Type -p Desktop -p Active -p Remote -p Class 2>/dev/null | tr '\n' ' ')
    say "session $s: $info"
    case $info in
        *"Name=$user "*Type=wayland*|*"Name=$user "*Type=x11*) found=$s ;;
    esac
done
[ -n "$found" ] && say "graphical session of $user: $found" || say "graphical session of $user: none"
for t in gnome-screenshot gdbus xdotool ydotool import grim dpkg-deb; do
    say "tool $t: $(command -v $t || echo missing)"
done
say "sudo without password: $(sudo -n true 2>/dev/null && echo yes || echo no)"
say "existing data: $([ -e "$HOME/.local/share/amiscara-deck" ] && echo yes || echo no)"
say "existing desktop file: $(ls "$HOME"/.local/share/applications/*amiscara* /usr/share/applications/*amiscara* 2>/dev/null | tr '\n' ' ')"
