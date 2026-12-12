# vid-down v2 on a Raspberry Pi 5

Commands assume the user is `pi` with home `/home/pi`. Swap in your own username where needed.

The bot uses Telegram's regular Bot API, so Telegram's bot limits apply:

- **50 MB**: the largest file the bot can send. For bigger videos, yt-dlp first picks the best quality that fits (e.g. 720p instead of 1080p). If no version fits, or the site only offers one file (Instagram, Erome, 4chan), ffmpeg compresses the video to fit. That can take several minutes on the Pi. Very long videos that would come out unwatchable get "That video is too long to fit in 50 MB, even compressed."
- **1 GB**: the most the bot will download from a site. Bigger videos are refused.
- **20 MB**: the largest video you can `/trim` or `/convert`. Bots can't download bigger files from Telegram.
- **10 MB**: photos over this are sent as files instead of photos.

Every video is remuxed so it plays in Telegram **and WhatsApp**: MP4 with faststart, H.264 in 8-bit 4:2:0 (other codecs and 10-bit/4:4:4 are re-encoded), and AAC stereo at 128 kbps or less. Mono audio is copied to both sides. Stereo whose sound is only on one side gets that side copied to both. Real stereo is kept. The log shows a `Remux check` line with the decision for each file.

## 1. System packages

```bash
sudo apt update
sudo apt install -y ffmpeg python3-venv git
```

`ffmpeg` here is the Debian/ARM build. Don't copy the old Windows `ffmpeg_bin` folder from v1.

## 2. RAM scratch space

```bash
cat ~/vid-down/deploy/fstab.line          # fix uid/gid with: id -u; id -g
sudoedit /etc/fstab                       # paste the tmpfs line
sudo mkdir -p /mnt/vid-down-ram && sudo mount /mnt/vid-down-ram
df -h /mnt/vid-down-ram                   # shows 2.0G
```

If the tmpfs is missing, the bot still runs and uses the overflow folder on the SD card.

## 3. Code, venv, config

```bash
git clone <your repo or copy the folder> ~/vid-down        # or unzip vid-down-v2.zip to ~/vid-down
cd ~/vid-down
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

mkdir -p ~/.config/vid-down ~/.local/share/vid-down/secrets
chmod 700 ~/.config/vid-down ~/.local/share/vid-down/secrets
cp deploy/vid-down.env.example ~/.config/vid-down/vid-down.env
chmod 600 ~/.config/vid-down/vid-down.env
nano ~/.config/vid-down/vid-down.env      # token, your user ID, friends' IDs, IG user agent
```

Find a Telegram user ID by messaging @userinfobot. Secrets never live inside `~/vid-down`, so you can zip or share that folder safely.

**Cutover:** run v2 on the **test bot** token first (the one v1 runs as today). Stop v1 before starting v2, since two programs can't poll the same token. The official bot keeps running untouched. To switch the official bot later, put its token in `vid-down.env` and restart.

## 4. Service

```bash
mkdir -p ~/.config/systemd/user
cp deploy/vid-down.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now vid-down.service
sudo loginctl enable-linger "$USER"       # start at boot without logging in

journalctl --user -u vid-down -f           # live logs (token and cookies are redacted)
systemctl --user status vid-down
```

### Personalities

The bot is called **Pochi**. Each person picks how she talks with the 🎭 button in `/settings`: **Pochi (anime girl)**, the default, or **Normal** (plain, short messages). All the wording lives in `vid_down/text/pochi.py` and `vid_down/text/normal.py`. Edit the lines there, but keep the `{placeholders}`. Both files must have the same message names, and the tests check that. The bot sets its own name, bio, description and "/" menus every time it starts, from `vid_down/bot/identity.py`. Friends see their 7 commands, and you see those plus the 6 boss commands. Only the profile picture needs @BotFather (`/setuserpic`). To see someone's stats, tap their name under your `/info` card, or send `/info Ana`. To bring over someone's numbers from the old bot, send their v1 `stats.json` to the bot as a file. You can also send a file with a list of several people. The old numbers are added on top of the new ones, and sending the same file again replaces them instead of counting them twice.

### Reading the console

Many Raspberry Pi setups keep logs only in memory: they vanish on every reboot or power cut, and a normal user can't read them (`journalctl` says "No journal files were found"). Run this once to keep up to 100 MB of logs on the SD card and let your user read them:

```
sudo mkdir -p /etc/systemd/journald.conf.d
printf '[Journal]\nStorage=persistent\nSystemMaxUse=100M\n' | sudo tee /etc/systemd/journald.conf.d/pochi.conf
sudo systemctl restart systemd-journald
sudo usermod -aG systemd-journal $USER
echo "alias pochi-logs='journalctl _SYSTEMD_USER_UNIT=vid-down.service -f -o cat -a'" >> ~/.bashrc
sudo reboot
```

After the reboot, `pochi-logs` shows Pochi's console live and in color. `-o cat` drops journalctl's own date/host/program prefix (Pochi's lines already have the time), and `-a` is needed because colored lines would otherwise be hidden as "blob data".


```
21:54:02  INFO           Pochi (vid-down v2) is online as @yourbot
21:54:05  INFO   6V0HNZ  ==> New job: TikTok link from Ana
21:54:17  INFO   6V0HNZ  Uploading 1 file (3.2 MB) to Telegram...
21:54:19  INFO   6V0HNZ  <== Done in 14 s
21:55:40  WARN   Q1X9KD  Instagram asked for a login, pausing it   [instagram.py:88]
```

Columns: time, level, job ID, what happened. Every job starts with `==>` and ends with `<== Done` or `<== Failed` plus the reason in plain words. Lines from the same job share an ID, so you can follow one download even when several run at once. File and line only show up on WARN and ERROR rows. Want the old v1 layout back? Set `VID_DOWN_LOG_STYLE=detailed` in the env file and restart.

Pochi updates yt-dlp, gallery-dl and streamlink herself every night between 4:30 and 6:00, only while nothing is downloading, and without restarting. She messages the boss when something actually updated. (Older installs had a `vid-down-update.timer` that restarted the bot; turn it off with `systemctl --user disable --now vid-down-update.timer`.)

## 5. Cookies (Instagram, X and Reddit)

- **Use a secondary Instagram account** for the bot's session, not your main one.
- Log in on a desktop browser and export cookies in **Netscape cookies.txt** format (e.g. the "Get cookies.txt LOCALLY" extension). Do one export each for instagram.com, x.com and reddit.com.
- Put that browser's exact user agent in `VID_DOWN_IG_USER_AGENT`.
- In Telegram, send the file to the bot **as a document**. A caption of `/cookies` is optional. The bot checks for `sessionid` / `auth_token` / `reddit_session` (or `token_v2`), keeps 3 backups, replies with the expiry date, and deletes your message.
- Reddit also needs `curl_cffi` (installed by `requirements.txt`), which lets yt-dlp look like a real browser. Without it, Reddit often answers "You've been blocked by network security".
- The bot warns you 7 days before a session cookie expires. If Instagram or X logs the session out, that site pauses and you get a message. Send fresh cookies with `/cookies` and it resumes.

## 5b. Adding and removing people

No config editing needed: in your chat with the bot (as the admin), either

- **share someone's contact** with the bot (works when they're saved in your phone's contacts), or
- send **`/adduser`** and pick them with the button (always works).

The bot confirms and sends them a welcome message. If Telegram doesn't allow that yet (they never opened the bot), it tells you to ask them to press Start. **`/removeuser`** takes someone off the same way, and **`/users`** lists everyone. People in `VID_DOWN_ALLOWED_USER_IDS` stay allowed and can only be removed from the config file.

## 5c. Personal settings and the channel

- **`/settings`** (everyone): on/off buttons for "Send TikTok slideshow music" (off by default) and "Delete my link once it's delivered" (on by default; the bot deletes your link message after the download arrives).
- **Share to a channel** (admin): add the bot to your Telegram channel as an **administrator with permission to post**. It links the channel and messages you. Every delivered download then gets a "📢 Share to <channel>" button (albums get it on a small message below them); tapping it reposts the same file in the channel. **`/channel`** shows the linked channel, lets you allow your friends to share too, or unlink it. Removing the bot from the channel unlinks it automatically.

## 5d. Updating from GitHub (`/update`)

Send `/update` to the bot. It fetches the newest code from GitHub and updates yt-dlp and gallery-dl. It tells you what changed, then restarts itself and says "Back online" when it's ready. It waits if a download is still running. It only ever moves forward to GitHub's version: if a file was edited on the Pi, it stops and tells you which one.

One-time setup: turn `~/vid-down` into a copy of the GitHub repo. Your `.venv`, env file, cookies and database stay where they are.

```
sudo apt install -y git
cd ~/vid-down
git init -q && git remote add origin https://github.com/manguitoverde-a11y/Pochi.git
git fetch origin && git checkout -f -B main --track origin/main
systemctl --user restart vid-down
```

The repo is public, so the Pi needs no password or key. If you ever make it private, the Pi needs a read-only key first. Run `ssh-keygen -t ed25519 -f ~/.ssh/vid_down_deploy -N ""` and add `~/.ssh/vid_down_deploy.pub` under the repo's **Settings → Deploy keys**. Add `Host github.com` / `IdentityFile ~/.ssh/vid_down_deploy` to `~/.ssh/config`. Then switch the remote with `git -C ~/vid-down remote set-url origin git@github.com:manguitoverde-a11y/Pochi.git`.

From then on, `/update` is all you need. You can also run `git -C ~/vid-down pull` and then `systemctl --user restart vid-down` by hand. The bot restarts by exiting with code 75, and the service's `Restart=on-failure` starts it again. On Windows there's no service, so start it again yourself.

## 6. Smoke checklist

Run this after install and after big changes. Watch `journalctl --user -u vid-down -f` while you go.

- [ ] `/start`, `/help`, `/status` and `/info` reply; the `/info` card disappears after 30 s. A non-allowlisted account gets "This is a private bot." once.
- [ ] Adding the bot to a group makes it leave.
- [ ] `/settings` toggles both options. With link deletion on, your link message disappears after the download arrives.
- [ ] Add the bot to your channel as admin → "Linked channel …" message. A download shows "📢 Share to …"; tapping it posts to the channel and the button turns into "✅ Shared to …".
- [ ] `/adduser` → pick a friend → "✅ … can now use the bot", and they get the welcome. `/users` lists them; `/removeuser` takes them off and they get "This is a private bot." again.
- [ ] One link per site: YouTube video, YouTube Short, Instagram post, reel, carousel (>1 photo), story, `/share/` link, X post with video, X post with 4 photos, TikTok video, TikTok photo post (slideshow), Reddit video, Reddit single image, Reddit gallery, Facebook / `fb.watch`, Erome album, `i.4cdn.org` webm, Twitch clip. A Twitch channel link → "I can't download from this link." A Bunkr album or file link (not the homepage) arrives via gallery-dl, up to 10 files.
- [ ] One message with two links → two "Queued" messages, both delivered.
- [ ] The same link again → arrives instantly (cache) with no new download in the logs.
- [ ] A 10–20 minute YouTube video (over 50 MB at 1080p) arrives at a lower quality, with no "Compressing" step.
- [ ] A long Instagram reel or X video over 50 MB shows "🗜 Compressing…" and arrives under 50 MB.
- [ ] A 3-hour video → "That video is too long to fit in 50 MB, even compressed."
- [ ] `/trim 0:05-0:15` in a video's caption. `/trim exact 0:05-0:15` as a reply to a video. `/trim 0:15-0:05` gives the end-time error. `/trim` replying to a text message gives "Reply to a video…". `/trim` on a video over 20 MB gives "That file is over 20 MB…".
- [ ] `/convert` on a .webm or .mkv under 20 MB → playable MP4.
- [ ] A video with sound on only one side → arrives with sound on both sides (check with headphones), and the log says "left/right copied to both sides". Forward one result to WhatsApp and check it plays.
- [ ] `/cookies` with the Instagram, X and Reddit files → ✅ replies, and the message is deleted.
- [ ] Forced Instagram cooldown: set `VID_DOWN_IG_DAILY_BUDGET=1`, restart, send two Instagram links → the second says "Instagram is cooling down…". `/status` shows the limit. Set it back to 40.
- [ ] `systemctl --user restart vid-down` while a download runs → the job reruns after restart and arrives.
- [ ] The bot keeps replying to `/status` while a download runs.
- [ ] While a job runs, the chat header shows "recording video…" (downloading/processing) and then "sending video…" (uploading), for the whole job.

## 7. Where things live

| What | Where |
|---|---|
| Code | `~/vid-down/` |
| Config (token etc.) | `~/.config/vid-down/vid-down.env` |
| Database, cookies | `~/.local/share/vid-down/` (`secrets/` is mode 700) |
| Scratch | `/mnt/vid-down-ram` (tmpfs), overflow `~/.local/share/vid-down/overflow` |

## 8. Testing on a Windows PC

```powershell
winget install Python.Python.3.12      # or python.org; tick "Add python.exe to PATH"
winget install Gyan.FFmpeg             # then open a NEW terminal; check: ffmpeg -version
cd C:\vid-down                         # wherever you unzipped it
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
mkdir $HOME\.config\vid-down
copy deploy\vid-down.env.example $HOME\.config\vid-down\vid-down.env
notepad $HOME\.config\vid-down\vid-down.env
.venv\Scripts\python -m vid_down       # Ctrl+C to stop
```

There's no RAM disk on Windows, so downloads go to `%USERPROFILE%\.local\share\vid-down\overflow`. Data and cookies live under `%USERPROFILE%\.local\share\vid-down`. For more detailed logs, run `$env:VID_DOWN_LOG_LEVEL="DEBUG"` before starting.

## 9. Development

`pip install pytest anyio` (in a dev venv), then `pytest -q`. The ffmpeg tests run when ffmpeg is on PATH. Nothing outside `vid_down/bot/`, `vid_down/app.py` and `vid_down/delivery/aiogram_api.py` needs aiogram, so the core can be tested anywhere.
