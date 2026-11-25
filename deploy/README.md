# vid-down v2 on a Raspberry Pi 5

Commands assume the user is `pi` with home `/home/pi`. Swap in your own username where needed.

## 1. System packages

```bash
sudo apt update
sudo apt install -y ffmpeg python3-venv git \
    make cmake g++ gperf zlib1g-dev libssl-dev        # for building telegram-bot-api
```

`ffmpeg` here is the Debian/ARM build. Don't copy the old Windows `ffmpeg_bin` folder from v1.

## 2. Local Bot API server (one-time build, ~30–60 min on a Pi 5)

```bash
git clone --recursive https://github.com/tdlib/telegram-bot-api.git ~/src/telegram-bot-api
cd ~/src/telegram-bot-api && mkdir -p build && cd build
cmake -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX:PATH=/usr/local ..
cmake --build . --target install -j 2          # -j 2 keeps RAM use sane
telegram-bot-api --version
```

You need `api_id` and `api_hash` from <https://my.telegram.org> → *API development tools* (one time).

## 3. RAM scratch space

```bash
cat ~/vid-down/deploy/fstab.line          # fix uid/gid with: id -u; id -g
sudoedit /etc/fstab                       # paste the tmpfs line
sudo mkdir -p /mnt/vid-down-ram && sudo mount /mnt/vid-down-ram
df -h /mnt/vid-down-ram                   # shows 3.0G
```

If the tmpfs is missing, the bot still runs and uses the overflow folder on the SD card.

## 4. Code, venv, config

```bash
git clone <your repo or copy the folder> ~/vid-down        # or unzip vid-down-v2.zip to ~/vid-down
cd ~/vid-down
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

mkdir -p ~/.config/vid-down ~/.local/share/vid-down/secrets
chmod 700 ~/.config/vid-down ~/.local/share/vid-down/secrets
cp deploy/vid-down.env.example ~/.config/vid-down/vid-down.env
chmod 600 ~/.config/vid-down/vid-down.env
nano ~/.config/vid-down/vid-down.env      # token, api_id/hash, your user ID, friends' IDs, IG user agent
```

Find a Telegram user ID by messaging @userinfobot. Secrets never live inside `~/vid-down`, so you can zip or share that folder safely.

## 5. Switch the bot to the local server (one-time `logOut`)

A bot can only talk to one API server. Before the first start on the local server, log the bot out of Telegram's cloud API **once**:

```bash
curl -s "https://api.telegram.org/bot<TOKEN>/logOut"      # → {"ok":true,"result":true}
```

After `logOut` you can't use the cloud API with that token for ~10 minutes. That's fine: v2 only uses the local server.

**Cutover plan:** run v2 on the **test bot** token first (the one v1 runs as today). Stop v1 before starting v2, since both can't poll the same token. The official bot keeps running untouched. To switch the official bot later, do the same `logOut` with its token, then put that token in `vid-down.env` and restart.

## 6. Services

```bash
mkdir -p ~/.config/systemd/user
cp deploy/*.service deploy/*.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now telegram-bot-api.service vid-down.service vid-down-update.timer
sudo loginctl enable-linger "$USER"       # start at boot without logging in

journalctl --user -u vid-down -f           # live logs (token and cookies are redacted)
systemctl --user status telegram-bot-api vid-down
```

The weekly timer updates yt-dlp and gallery-dl (Monday 04:30) and restarts the bot. Run it by hand with `systemctl --user start vid-down-update.service`.

## 7. Cookies (Instagram and X)

- **Use a secondary Instagram account** for the bot's session, not your main one.
- Log in on a desktop browser and export cookies in **Netscape cookies.txt** format (e.g. the "Get cookies.txt LOCALLY" extension). Do one export for instagram.com and one for x.com.
- Put that browser's exact user agent in `VID_DOWN_IG_USER_AGENT`.
- In Telegram, send the file to the bot **as a document**. A caption of `/cookies` is optional. The bot checks for `sessionid` / `auth_token`, keeps 3 backups, replies with the expiry date, and deletes your message.
- The bot warns you 7 days before a session cookie expires. If Instagram or X logs the session out, that site pauses and you get a message. Send fresh cookies with `/cookies` and it resumes.

## 8. Smoke checklist

Run this after install and after big changes. Watch `journalctl --user -u vid-down -f` while you go.

- [ ] `/start`, `/help`, `/status` reply. A non-allowlisted account gets "This is a private bot." once.
- [ ] Adding the bot to a group makes it leave.
- [ ] One link per site: YouTube video, YouTube Short, Instagram post, reel, carousel (>1 photo), story, `/share/` link, X post with video, X post with 4 photos, TikTok, Reddit video, Reddit gallery, Facebook / `fb.watch`, Erome album, `i.4cdn.org` webm, Twitch clip. A Twitch channel link → "I can't download from this link."
- [ ] One message with two links → two "Queued" messages, both delivered.
- [ ] The same link again → arrives instantly (cache) with no new download in the logs.
- [ ] A video over 50 MB arrives as a playable video (local server working).
- [ ] `/trim 0:05-0:15` in a video's caption. `/trim exact 0:05-0:15` as a reply to a video. `/trim 0:15-0:05` gives the end-time error. `/trim` replying to a text message gives "Reply to a video…".
- [ ] `/convert` on a video over 20 MB (e.g. a .webm or .mkv) → playable MP4.
- [ ] `/cookies` with the Instagram file, then with the X file → ✅ replies, and the message is deleted.
- [ ] Forced Instagram cooldown: set `VID_DOWN_IG_DAILY_BUDGET=1`, restart, send two Instagram links → the second says "Instagram is cooling down…". `/status` shows the limit. Set it back to 40.
- [ ] `systemctl --user restart vid-down` while a long download runs → the job reruns after restart and arrives.
- [ ] The bot keeps replying to `/status` while a long download runs.

## 9. Where things live

| What | Where |
|---|---|
| Code | `~/vid-down/` |
| Config (token etc.) | `~/.config/vid-down/vid-down.env` |
| Database, cookies | `~/.local/share/vid-down/` (`secrets/` is mode 700) |
| Bot API server files | `~/.local/share/vid-down/bot-api/` |
| Scratch | `/mnt/vid-down-ram` (tmpfs), overflow `~/.local/share/vid-down/overflow` |

## 10. Development

`pip install pytest anyio` (in a dev venv), then `pytest -q`. The ffmpeg tests run when ffmpeg is on PATH. Nothing outside `vid_down/bot/`, `vid_down/app.py` and `vid_down/delivery/aiogram_api.py` needs aiogram, so the core can be tested anywhere.
