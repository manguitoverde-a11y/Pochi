#!/usr/bin/env bash
# Pochi installer: one command sets everything up. Safe to run again: it repairs and updates her.
#
#   curl -sSL https://raw.githubusercontent.com/manguitoverde-a11y/Pochi/main/install.sh | bash
#
# It asks two things (bot token, your Telegram ID), offers 🚀 big files, and does the rest: packages, code, Python,
# a clean config, the RAM disk, the logs and `pochi-logs`, the service, start at boot,
# and (if you want it) the small AI engine for the experimental 🧠 switch.
set -euo pipefail

REPO="https://github.com/manguitoverde-a11y/Pochi.git"
APP="$HOME/pochi"
CONF_DIR="$HOME/.config/pochi"
CONF="$CONF_DIR/pochi.env"
UNIT_DIR="$HOME/.config/systemd/user"
RAM="/mnt/pochi-ram"

say() { printf '\n\033[1;35m💕 %s\033[0m\n' "$*"; }
ok()  { printf '   ✅ %s\n' "$*"; }
LOG="$HOME/pochi-install.log"
die() { printf '\n❌ %s\n   (everything the installer did is in %s)\n' "$*" "$LOG" >&2; exit 1; }
step() { printf '   … %s\n' "$*"; }
# Show progress, one short line per package or download; the full output goes to the log.
# On a screen the line rewrites itself (\r) instead of scrolling; anywhere else every line is kept.
[ -t 1 ] && POCHI_TTY=${POCHI_TTY:-1} || POCHI_TTY=${POCHI_TTY:-0}
one_line() {
  if [ "${POCHI_TTY:-0}" = 1 ]; then
    local l seen=0
    while IFS= read -r l; do printf '\r\033[K%s' "${l:0:70}"; seen=1; done
    [ "$seen" = 1 ] && printf '\n'
  else
    cat
  fi
  return 0
}
show_apt() { tee -a "$LOG" | { grep --line-buffered -E '^(Unpacking|Setting up) ' \
                                 | sed -u -E 's/^(Unpacking|Setting up) ([^ ]+).*/   · \1 \2/' || true; } | one_line; }
show_pip() { tee -a "$LOG" | { grep --line-buffered -E '^(Collecting|Successfully installed)' \
                                 | sed -u -E 's/^(Collecting [^ ]+).*/   · \1/; s/^(Successfully installed).*/   · \1/' || true; } | one_line; }
apt_install() {
  sudo env DEBIAN_FRONTEND=noninteractive NEEDRESTART_SUSPEND=1 NEEDRESTART_MODE=l \
    apt-get install -y -o Dpkg::Use-Pty=0 "$@" 2>&1 | show_apt
}

[ "$(id -u)" -ne 0 ] || die "Run this as your normal user, not with sudo. It asks for your password when it needs it."
command -v apt-get >/dev/null || die "This installer is for Raspberry Pi OS (or Debian/Ubuntu)."
{ : </dev/tty; } 2>/dev/null || die "Run this in a terminal: it needs to ask you two questions."
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"

say "1/9 Installing what Pochi needs (ffmpeg, git, Python, build tools for 🚀 big files)…"
: > "$LOG"
if [ -d /etc/needrestart/conf.d ]; then
  # The "Restarting services…" check after installing packages can hang for a long time: make it only
  # list what could be restarted (it never restarts anything, never asks).
  echo "\$nrconf{restart} = 'l';" | sudo tee /etc/needrestart/conf.d/pochi.conf >/dev/null
fi
step "finishing anything a stopped install left half done"
sudo env DEBIAN_FRONTEND=noninteractive NEEDRESTART_SUSPEND=1 dpkg --configure -a >>"$LOG" 2>&1 || true
step "checking for package updates (about a minute)"
sudo apt-get update -q >>"$LOG" 2>&1 || die "Couldn't check for packages (is the Pi online?)"
step "ffmpeg, git and Python"
apt_install ffmpeg git python3-venv python3-pip fonts-dejavu-core || die "Couldn't install ffmpeg, git or Python"
apt_install 7zip >/dev/null 2>&1 || apt_install p7zip-full >/dev/null 2>&1 || true   # rar/7z in torrents (optional)
step "build tools for 🚀 big files (only used if you turn it on; a few minutes the first time)"
apt_install cmake g++ gperf make zlib1g-dev libssl-dev || die "Couldn't install the build tools"
ok "packages ready"

# Pochi used to be called vid-down: move an old setup to the new names once (keeps everything).
OLD_APP="$HOME/vid-down"; OLD_CONF_DIR="$HOME/.config/vid-down"; OLD_RAM="/mnt/vid-down-ram"
OLD_DATA="$HOME/.local/share/vid-down"; DATA="$HOME/.local/share/pochi"
MOVED=""
if [ -d "$OLD_APP" ] || [ -d "$OLD_CONF_DIR" ] || [ -d "$OLD_DATA" ] || [ -f "$UNIT_DIR/vid-down.service" ]; then
  say "Pochi has a new name: moving your old vid-down setup to pochi (everything is kept)…"
  systemctl --user disable --now vid-down.service >/dev/null 2>&1 || true
  rm -f "$UNIT_DIR/vid-down.service"
  if [ -d "$OLD_APP" ] && [ ! -e "$APP" ]; then mv "$OLD_APP" "$APP"; MOVED=1; fi
  if [ -d "$OLD_CONF_DIR" ] && [ ! -e "$CONF_DIR" ]; then mv "$OLD_CONF_DIR" "$CONF_DIR"; fi
  if [ -f "$CONF_DIR/vid-down.env" ] && [ ! -e "$CONF" ]; then mv "$CONF_DIR/vid-down.env" "$CONF"; fi
  if [ -d "$OLD_DATA" ] && [ ! -e "$DATA" ]; then mv "$OLD_DATA" "$DATA"; fi
  if [ -f "$DATA/vid-down.db" ] && [ ! -e "$DATA/pochi.db" ]; then
    for s in "" -wal -shm; do if [ -f "$DATA/vid-down.db$s" ]; then mv "$DATA/vid-down.db$s" "$DATA/pochi.db$s"; fi; done
  fi
  sudo sed -i "\\| $OLD_RAM |d" /etc/fstab
  if mountpoint -q "$OLD_RAM"; then sudo umount "$OLD_RAM" || true; fi
  sudo rmdir "$OLD_RAM" 2>/dev/null || true
  ok "moved to ~/pochi, ~/.config/pochi and ~/.local/share/pochi"
fi

say "2/9 Getting Pochi's code…"
if [ -d "$APP/.git" ]; then
  git -C "$APP" pull --ff-only -q || die "Couldn't update $APP (were files changed by hand?). Move that folder away and run this again."
  ok "updated $APP"
elif [ -e "$APP" ]; then
  mv "$APP" "$APP.old-$(date +%Y%m%d-%H%M%S)"
  git clone -q "$REPO" "$APP"
  ok "downloaded to $APP (the old folder was kept aside)"
else
  git clone -q "$REPO" "$APP"
  ok "downloaded to $APP"
fi

say "3/9 Setting up Python…"
if [ -n "$MOVED" ] || ! "$APP/.venv/bin/python" -c 'import sys' 2>/dev/null; then
  python3 -m venv --clear "$APP/.venv"      # new, moved (its paths changed), or broken by a Python upgrade
fi
step "Python's tools (a few minutes the first time)"
"$APP/.venv/bin/pip" install --upgrade pip 2>&1 | show_pip || die "Couldn't update pip"
"$APP/.venv/bin/pip" install -r "$APP/requirements.txt" 2>&1 | show_pip || die "Couldn't install Python's tools"
ok "Python ready"

say "4/9 Config…"
mkdir -p "$CONF_DIR"
(cd "$APP" && .venv/bin/python -m pochi.install "$CONF" </dev/tty)
ok "config ready (everything else uses Pochi's own defaults)"

say "5/9 RAM disk for downloads (so the SD card isn't worn out)…"
mem_mb=$(awk '/MemTotal/ {print int($2 / 1024)}' /proc/meminfo)
size_mb=$(( mem_mb / 2 < 2048 ? mem_mb / 2 : 2048 ))
line="tmpfs  $RAM  tmpfs  size=${size_mb}M,mode=0700,uid=$(id -u),gid=$(id -g),noatime,nodev,nosuid  0  0"
sudo sed -i "\\| $RAM |d" /etc/fstab
echo "$line" | sudo tee -a /etc/fstab >/dev/null
sudo mkdir -p "$RAM"
if mountpoint -q "$RAM"; then sudo mount -o remount "$RAM"; else sudo mount "$RAM"; fi
ok "${size_mb} MB RAM disk at $RAM"

say "6/9 Logs and the pochi-logs command…"
sudo mkdir -p /etc/systemd/journald.conf.d
printf '[Journal]\nStorage=persistent\nSystemMaxUse=100M\n' | sudo tee /etc/systemd/journald.conf.d/pochi.conf >/dev/null
sudo systemctl restart systemd-journald
sudo usermod -aG systemd-journal "$USER"
chmod +x "$APP/deploy/pochi-logs"
sudo ln -sf "$APP/deploy/pochi-logs" /usr/local/bin/pochi-logs
[ -f "$HOME/.bashrc" ] && sed -i '/alias pochi-logs=/d' "$HOME/.bashrc"
ok "logs are kept across restarts; type pochi-logs to watch her"

say "7/9 Experimental AI (optional)…"
if command -v ollama >/dev/null; then
  ok "the AI engine (Ollama) is already installed; turn the AI on in Telegram: /settings → 👑 Boss settings → 🧠"
else
  printf '   Pochi can use a small AI model (about 1 GB) to write fresh lines while Pochi is idle.\n'
  printf '   It only uses RAM while you have it switched on in Telegram. Install it? [y/N] '
  read -r want_ai </dev/tty || want_ai=""
  case "$want_ai" in
    [yYsS]*) curl -fsSL https://ollama.com/install.sh | sh
             ok "AI engine installed; turn it on in Telegram: /settings → 👑 Boss settings → 🧠" ;;
    *)       ok "skipped (run this installer again any time to add it)" ;;
  esac
fi

if command -v ollama >/dev/null && [ ! -f /etc/systemd/system/ollama.service.d/pochi.conf ]; then
  step "Memory limits for the AI (one model at a time; if RAM runs out, the AI stops first, never Pochi)"
  sudo mkdir -p /etc/systemd/system/ollama.service.d
  printf '[Service]\nEnvironment=OLLAMA_MAX_LOADED_MODELS=1\nEnvironment=OLLAMA_NUM_PARALLEL=1\nMemoryMax=60%%\nOOMScoreAdjust=800\n' \
    | sudo tee /etc/systemd/system/ollama.service.d/pochi.conf >/dev/null
  sudo systemctl daemon-reload && sudo systemctl restart ollama || true
fi

if command -v ollama >/dev/null && ! ls /usr/share/hunspell/es*.dic >/dev/null 2>&1; then
  step "Spanish spelling check for her AI lines"
  apt_install hunspell hunspell-es || true
fi

say "8/9 Starting Pochi (she'll start by herself at every boot)…"
mkdir -p "$UNIT_DIR"
cp "$APP/deploy/pochi.service" "$UNIT_DIR/pochi.service"
systemctl --user disable --now vid-down-update.timer >/dev/null 2>&1 || true   # old Monday updater
rm -f "$UNIT_DIR/vid-down-update.timer" "$UNIT_DIR/vid-down-update.service"
if systemctl list-unit-files vidz-bot.service 2>/dev/null | grep -q '^vidz-bot.service'; then
  sudo systemctl disable --now vidz-bot.service >/dev/null 2>&1 || true        # the old bot
  sudo systemctl mask vidz-bot.service >/dev/null 2>&1 || true
fi
sudo loginctl enable-linger "$USER"
systemctl --user daemon-reload
touch "$CONF_DIR/just-installed"
systemctl --user enable -q pochi.service
systemctl --user restart pochi.service
if [ -f "$UNIT_DIR/pochi-bigfiles.service" ]; then   # 🚀 big files: Pochi rewrites it with the new paths
  ok "big files server: Pochi restarts it with the new folders"
fi

say "9/9 Checking she's awake…"
sleep 10
restarts=$(systemctl --user show pochi.service -p NRestarts --value 2>/dev/null || echo 0)
if systemctl --user is-active -q pochi.service && [ "${restarts:-0}" = "0" ]; then
  ok "Pochi is running! She'll message you on Telegram in a moment 💕"
else
  journalctl --user -u pochi.service -n 15 --no-pager -o cat 2>/dev/null || true
  die "Pochi didn't start properly. The lines above say why (a wrong bot token is the usual one). Run this again to fix it."
fi

cat <<EOF

All done! What's next:
  • Moving from another Pi? Send Pochi your latest /backup file and tap ✅ Restore.
  • Send your cookies.txt files (Instagram, X, Reddit) to Pochi as documents.
  • Watch her live: pochi-logs   (log out and back in once so it won't ask for your password)
  • Run this installer again anytime to repair or update her.
EOF
