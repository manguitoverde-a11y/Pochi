# Pochi on a Raspberry Pi

## 1. Install: one command

In a terminal on the Pi, as your normal user (not root):

```bash
curl -sSL https://raw.githubusercontent.com/manguitoverde-a11y/Pochi/main/install.sh | bash
```

It asks two things, the **bot token** (from @BotFather) and **your Telegram ID** (message @userinfobot), plus your browser's user agent for Instagram and the two numbers for 🚀 big files, which you can both skip. Then it does everything else:

1. installs ffmpeg, git and Python's tools (and the build tools big files needs)
2. downloads Pochi into `~/pochi` and sets up her Python environment
3. writes a small config with just your answers
4. sets up the RAM disk for downloads (half your RAM, up to 2 GB)
5. keeps logs across restarts and adds the `pochi-logs` command
6. installs the service and turns on start-at-boot, and retires leftovers from older setups (the Monday update timer, the old vidz-bot)
7. starts Pochi and checks she's running; she messages you "✅ I'm set up and running!"

**Coming from the old name (vid-down)?** Run the same command once. It stops the old `vid-down` service, moves `~/vid-down`, `~/.config/vid-down` and `~/.local/share/vid-down` to their `pochi` names (the database becomes `pochi.db`), swaps the RAM disk to `/mnt/pochi-ram`, renames the `VID_DOWN_…` settings to `POCHI_…` and starts the new `pochi` service. Until then, /update keeps the old setup running as it is, and Pochi reminds you once in Telegram.

**Run it again any time.** On a Pi that already has Pochi it repairs and updates her. It keeps your token, ID and friends, saves a copy of the old config next to it, and resets everything else to Pochi's own defaults.

## 2. Moving to a new Pi

1. Run the install command on the new Pi.
2. Send Pochi your latest `/backup` file and tap ✅ **Restore**: stats, friends, settings and history come back.
3. Send your `cookies.txt` files again (they're never in backups, on purpose).
4. Turn the old Pi's Pochi off (`systemctl --user disable --now pochi`): two copies can't share a bot token.

## 3. Settings

The config file (`~/.config/pochi/pochi.env`) only holds what Pochi can't know herself: the bot token, your ID, friends added there, the Instagram user agent, and where data lives if you moved it. Every time she starts, she comments out anything else she finds in it and uses her own defaults (time limits, sizes, Instagram pacing, logging). Settings meant to be changed live in Telegram: `/settings` for everyone, **👑 Boss settings** for you (Instagram's daily limit, big files, the AI).

Normally the bot uses Telegram's regular Bot API, so Telegram's bot limits apply (🚀 big files, below, raises them):

- **50 MB**: the largest file the bot can send. For bigger videos, yt-dlp first picks the best quality that fits (e.g. 720p instead of 1080p). If no version fits, or the site only offers one file (Instagram, Erome, 4chan), ffmpeg compresses the video to fit. That can take several minutes on the Pi. Very long videos that would come out unwatchable get "That video is too long to fit in 50 MB, even compressed."
- **1 GB**: the most the bot will download from a site. Bigger videos are refused.
- **20 MB**: the largest video you can `/trim` or `/convert`. Bots can't download bigger files from Telegram.
- **10 MB**: photos over this are sent as files instead of photos.

Every video is remuxed so it plays in Telegram **and WhatsApp**: MP4 with faststart, H.264 in 8-bit 4:2:0 (other codecs and 10-bit/4:4:4 are re-encoded), and AAC stereo at 128 kbps or less. Mono audio is copied to both sides. Stereo whose sound is only on one side gets that side copied to both. Real stereo is kept. The log shows a `Remux check` line with the decision for each file.

### Personalities

Pochi talks like a sweet anime girl (`pochi/text/pochi.py`). The 🎩 **Concierge** switch in `/settings` makes her calm and formal instead (`pochi/text/normal.py`; its key is still `normal`). Anyone who had picked the old Pochi-Bot or Alien Pochi gets Pochi. The wording lives in `pochi/text/`. Edit the lines there, but keep the `{placeholders}`; the tests check both voices have every message. Pochi sets her own name, bio and "/" menus every time she starts, from `pochi/bot/identity.py`. Only the profile picture needs @BotFather (`/setuserpic`). To see someone's stats, tap their name under your `/info` card, or send `/info Ana`. To bring over someone's numbers from the old bot, send their v1 `stats.json` as a file.

### 🧠 Experimental AI

With the AI engine installed (the installer's optional step, or `curl -fsSL https://ollama.com/install.sh | sh`), the boss can turn on **🧠 AI** in Boss settings. The first time, Pochi downloads a small model (Qwen 2.5 1.5B, about 1 GB) and says when it's ready. The 🔄 Model button tries the others (qwen3:1.7b, qwen3.5:2b, gemma3:1b); the old one is deleted to save space. While it's on:

- She writes fresh Pochi lines a couple ahead, only while nothing is being squished. Each line must keep the same `{placeholders}`, commands and numbers as the saved ones, stay short, avoid banned words (and stay lowercase for Pochi), or it's thrown away. Messages use an AI line when one is ready and a saved one otherwise, so nobody waits. The Concierge's lines, the welcome and /start are never AI-written.
- When someone sends text instead of a link, she answers in their voice (Pochi or the Concierge) in a sentence or two (or the usual "send me a link" if the AI is slow or misbehaves).
- The model uses 2 of the 4 cores and unloads itself after 5 idle minutes. Turning the switch off unloads it right away. The Boss page shows lines written, % rejected and average time, to judge whether to keep it.

### 📲 Inline mode (in any chat)

Friends type `@` + Pochi's username and a link in any chat, group chats included, even ones Pochi isn't in. She offers *Send this video* and *Just the sound*; picking one posts a placeholder "via @…" that shows her progress and then turns into the file. If she already has that link on Telegram, it posts instantly. The download runs like any other link, in that person's own Pochi chat (Telegram only lets a bot put a file into an inline message once it's on Telegram), so they get a copy there too. Albums: the first item goes in the chat, the rest are in their Pochi chat. People who aren't allowed see "🔒 Pochi is private" and nothing is posted.

It needs two switches in **@BotFather** (once): `/setinline` (pick the bot, type a hint like "paste a link…") and `/setinlinefeedback` → 100% (so Pochi learns which result was picked).

### 🚀 Big files

Off by default. With it on, Pochi runs her own Telegram server on the Pi (`telegram-bot-api`, made by Telegram) and can send **and receive** files up to **1.5 GB**:

- Videos up to **150 MB and 5 minutes** are still squeezed to about 40 MB, so they play inside WhatsApp chats.
- Anything longer or bigger is only repackaged (seconds, no quality lost) and sent as it is, up to 1.5 GB. Over that: "try /trim".
- Videos over 64 MB get a **📱 WhatsApp?** button. It opens a pop-up: WhatsApp only takes them as a Document (Attach → Document).
- `/trim` and `/convert` work on videos people send up to 1.5 GB (instead of 20 MB).

**Turning it on:** 👑 Boss settings → 🚀 Big files → ✅ Yes, turn on. Telegram needs two numbers, `api_id` and `api_hash`: log in at my.telegram.org → API development tools (any app name). The installer asks for them, or paste both in the chat (`1234567 a1b2…`) when Pochi asks; she deletes that message right away and keeps them in the private config. The first time she builds the server (about 30–60 minutes, progress shown in the chat), then switches and restarts herself.

**Turning it off:** tap 🚀 again → ⬇️ Yes, turn off. She stops the server (frees its RAM and CPU) and goes back to Telegram's regular server. Telegram makes a bot wait **10 minutes** after leaving the regular server before it can come back, so if big files was on for less than that she pauses for the rest; links sent meanwhile wait and nothing is lost. Both buttons ask first, with a warning, so a stray tap does nothing.

If the server doesn't answer at startup, she goes back to normal by herself and tells you (a wrong `api_id`/`api_hash` is the usual reason). The server is its own service, `pochi-bigfiles`; its program is `~/.local/bin/telegram-bot-api` and its files are in `~/.local/share/pochi/bot-api` (files older than a day are tidied at each start).

### Reading the console

Type `pochi-logs` to watch Pochi live and in color (Ctrl+C stops watching; she keeps running). `pochi-logs -n 200` shows older lines instead. Until you log out and back in once after installing, it asks for your password.

```
21:54:02  INFO           Pochi is online as @yourbot
21:54:05  INFO   6V0HNZ  ==> New job: TikTok link from Ana
21:54:17  INFO   6V0HNZ  Uploading 1 file (3.2 MB) to Telegram...
21:54:19  INFO   6V0HNZ  <== Done in 14 s
21:55:40  WARN   Q1X9KD  Instagram asked for a login, pausing it   [instagram.py:88]
```

Columns: time, level, job ID, what happened. Every job starts with `==>` and ends with `<== Done` or `<== Failed` plus the reason in plain words. Lines from the same job share an ID, so you can follow one download even when several run at once.

Pochi updates yt-dlp, gallery-dl and streamlink herself every night between 4:30 and 6:00, only while nothing is downloading, and without restarting.

## 5. Cookies (Instagram, X and Reddit)

- **Use a secondary Instagram account** for the bot's session, not your main one.
- Log in on a desktop browser and export cookies in **Netscape cookies.txt** format (e.g. the "Get cookies.txt LOCALLY" extension). Do one export each for instagram.com, x.com and reddit.com.
- Put that browser's exact user agent in `POCHI_IG_USER_AGENT`.
- In Telegram, send the file to the bot **as a document**. A caption of `/cookies` is optional. The bot checks for `sessionid` / `auth_token` / `reddit_session` (or `token_v2`), keeps 3 backups, replies with the expiry date, and deletes your message.
- Reddit also needs `curl_cffi` (installed by `requirements.txt`), which lets yt-dlp look like a real browser. Without it, Reddit often answers "You've been blocked by network security".
- The bot warns you 7 days before a session cookie expires. If Instagram or X logs the session out, that site pauses and you get a message. Send fresh cookies with `/cookies` and it resumes.

## 5b. Adding and removing people

No config editing needed: in your chat with the bot (as the admin), either

- **share someone's contact** with the bot (works when they're saved in your phone's contacts), or
- send **`/adduser`** and pick them with the button (always works).

The bot confirms and sends them a welcome message. If Telegram doesn't allow that yet (they never opened the bot), it tells you to ask them to press Start. **`/removeuser`** takes someone off the same way, and **`/users`** lists everyone. People in `POCHI_ALLOWED_USER_IDS` stay allowed and can only be removed from the config file.

## 5c. Personal settings and the channel

- **`/settings`** (everyone): on/off buttons for "Send TikTok slideshow music" (off by default) and "Delete my link once it's delivered" (on by default; the bot deletes your link message after the download arrives).
- **Share to a channel** (admin): add the bot to your Telegram channel as an **administrator with permission to post**. It links the channel and messages you. Every delivered download then gets a "📢 Share to <channel>" button (albums get it on a small message below them); tapping it reposts the same file in the channel. **`/channel`** shows the linked channel, lets you allow your friends to share too, or unlink it. Removing the bot from the channel unlinks it automatically.

## 5d. Updating from GitHub (`/update`)

Send `/update` to the bot. It fetches the newest code from GitHub and updates yt-dlp and gallery-dl. It tells you what changed, then restarts itself and says "Back online" when it's ready. It waits if a download is still running. It only ever moves forward to GitHub's version: if a file was edited on the Pi, it stops and tells you which one.

One-time setup: turn `~/pochi` into a copy of the GitHub repo. Your `.venv`, env file, cookies and database stay where they are.

```
sudo apt install -y git
cd ~/pochi
git init -q && git remote add origin https://github.com/manguitoverde-a11y/Pochi.git
git fetch origin && git checkout -f -B main --track origin/main
systemctl --user restart pochi
```

The repo is public, so the Pi needs no password or key. If you ever make it private, the Pi needs a read-only key first. Run `ssh-keygen -t ed25519 -f ~/.ssh/pochi_deploy -N ""` and add `~/.ssh/pochi_deploy.pub` under the repo's **Settings → Deploy keys**. Add `Host github.com` / `IdentityFile ~/.ssh/pochi_deploy` to `~/.ssh/config`. Then switch the remote with `git -C ~/pochi remote set-url origin git@github.com:manguitoverde-a11y/Pochi.git`.

From then on, `/update` is all you need. You can also run `git -C ~/pochi pull` and then `systemctl --user restart pochi` by hand. The bot restarts by exiting with code 75, and the service's `Restart=on-failure` starts it again. On Windows there's no service, so start it again yourself.

## 6. Smoke checklist

Run this after install and after big changes. Watch `journalctl --user -u pochi -f` while you go.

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
- [ ] Forced Instagram cooldown: set `POCHI_IG_DAILY_BUDGET=1`, restart, send two Instagram links → the second says "Instagram is cooling down…". `/status` shows the limit. Set it back to 40.
- [ ] `systemctl --user restart pochi` while a download runs → the job reruns after restart and arrives.
- [ ] The bot keeps replying to `/status` while a download runs.
- [ ] While a job runs, the chat header shows "recording video…" (downloading/processing) and then "sending video…" (uploading), for the whole job.

## 7. Where things live

| What | Where |
|---|---|
| Code | `~/pochi/` |
| Config (token etc.) | `~/.config/pochi/pochi.env` |
| Database, cookies | `~/.local/share/pochi/` (`secrets/` is mode 700) |
| Scratch | `/mnt/pochi-ram` (tmpfs), overflow `~/.local/share/pochi/overflow` |
| 🚀 Big files server | `~/.local/bin/telegram-bot-api`, data `~/.local/share/pochi/bot-api`, service `pochi-bigfiles` |

## 8. Testing on a Windows PC

```powershell
winget install Python.Python.3.12      # or python.org; tick "Add python.exe to PATH"
winget install Gyan.FFmpeg             # then open a NEW terminal; check: ffmpeg -version
cd C:\pochi                         # wherever you unzipped it
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
mkdir $HOME\.config\pochi
copy deploy\pochi.env.example $HOME\.config\pochi\pochi.env
notepad $HOME\.config\pochi\pochi.env
.venv\Scripts\python -m pochi       # Ctrl+C to stop
```

There's no RAM disk on Windows, so downloads go to `%USERPROFILE%\.local\share\pochi\overflow`. Data and cookies live under `%USERPROFILE%\.local\share\pochi`. For more detailed logs, run `$env:POCHI_LOG_LEVEL="DEBUG"` before starting.

## 9. Development

`pip install pytest anyio` (in a dev venv), then `pytest -q`. The ffmpeg tests run when ffmpeg is on PATH. Nothing outside `pochi/bot/`, `pochi/app.py` and `pochi/delivery/aiogram_api.py` needs aiogram, so the core can be tested anywhere.
