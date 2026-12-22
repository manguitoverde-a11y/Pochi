# Pochi 💕

[![license: MIT](https://img.shields.io/badge/license-MIT-pink.svg)](LICENSE) [![tests](https://github.com/manguitoverde-a11y/Pochi/actions/workflows/tests.yml/badge.svg)](https://github.com/manguitoverde-a11y/Pochi/actions/workflows/tests.yml)

> *omg hi, i'm pochi 🥺 send me any link and i'll bring it right back to u 💕*

**Pochi is a private Telegram bot that lives on a Raspberry Pi at home.** Send her a link from TikTok, Instagram, X, Reddit, YouTube or hundreds of other sites, and she returns the video, photos or sound, ready to watch, keep or forward. She records live streams, fetches torrents through the cloud, adds subtitles in your language, and does it all with a personality of her own.

She answers only the people you invite, keeps no history of what they send, and never lets a password, token or name slip into a file or a log.

---

## Contents

- [Why Pochi](#why-pochi)
- [Using Pochi](#using-pochi)
- [What she can download](#what-she-can-download)
- [Commands](#commands)
- [Optional features](#optional-features)
- [Privacy and security](#privacy-and-security)
- [Looking after Pochi](#looking-after-pochi)
- [Set up your own](#set-up-your-own)
- [How she is built](#how-she-is-built)
- [Roadmap](#roadmap)
- [About this project](#about-this-project)

---

## Why Pochi

Most download bots live on someone else's server, keep logs you never see, and treat every user the same. Pochi was made the other way around:

- **Yours.** She runs on your own Pi, answers only your friends, and stores nothing she doesn't need.
- **Effortless.** Send a link, get the file. No menus to learn; a progress bar and a friendly voice keep you company.
- **Dependable.** Every change passes more than 1,200 automated tests. She resumes after a power cut, updates herself without dropping a download, and warns the boss before something breaks.
- **Delightful.** She reacts to the site you sent, the time of day, Costa Rican holidays and how long it's been since you last wrote. Small things, made with care.

## Using Pochi

1. **Ask the boss to let you in.** Pochi is private; strangers are politely turned away.
2. **Send her a link.** She replies at once, with a progress bar and, now and then, a word about the moment:
   ```
   another tiktok?? ur brainrot is showing 💀
   grabbing it… not me trying to impress u 💀
   💗💗💗💗🤍🤍🤍🤍🤍🤍 42%
   ```
3. **Receive your file.** Her messages and your link tidy themselves away after a minute, so the chat stays a clean wall of downloads.

Questions are welcome: ask her *"how do I blur?"* or *"¿cómo recorto un video?"*. Her answers are written by hand, so they are always correct, and she says so honestly when she doesn't know.

### Buttons under each download

| Button | What it does | How long it stays |
|---|---|---|
| 🎧 **Just the audio** | Sends that video's sound as an MP3, with the same caption | 1 minute |
| 🕵️‍♀️ **Blur** | Hides the video behind Telegram's spoiler effect; tap again to undo | 1 minute |
| 📢 **Share** | Posts it to the boss's channel, if there is one | 30 seconds |
| 📱 **WhatsApp?** | Explains how to share a very large video on WhatsApp | Until tapped |
| 💬 **Find subtitles** | Finds subtitles for a movie or episode in your language | Until tapped |

Each one works once: a second, impatient tap simply hears *"Already on it."*

### Your settings

`/settings` opens on three ready-made setups, so nobody has to understand a single switch:

| Vibe | What it does |
|---|---|
| 🧼 **Clean** *(the default)* | Your link is deleted once the file arrives; videos arrive clear |
| 🔗 **Collector** | Your link is deleted but kept in the caption; TikTok photo posts come with their song |
| 🕵️ **Private** | Your link is deleted; everything arrives blurred until tapped |

**🛠️ Choose things one by one** asks one plain question per screen: your link, blur (never, always, or a button per video), the TikTok song, subtitles (EN, ES or PT; a file or burned in), her voice, your name, and milestones. Settings that match no vibe show as 🛠️ Custom.

### Two voices

| Moment | Pochi 🌸 *(the default)* | Concierge 🎩 |
|---|---|---|
| Downloading | grabbing it… not me trying to impress u 💀 | ⬇️ One moment. I'm retrieving it now. |
| A large video | it's sooo big 😭 squishing it smol for u | 📦 A generous piece. I'm tailoring it to fit 50 MB. |
| A deleted post | it's gone 😭 deleted or private | I'm afraid there's nothing at that address. |
| Thanked | stop 😭 ur gonna make me blush | You're very welcome. |

Pochi is a playful, flirty online friend: teasing, dramatic about tiny things, always honest when something goes wrong, and never crude. The Concierge speaks like the night manager of a very good hotel. Each person picks their own.

🌐 **English or Spanish.** The boss picks one language for everyone in `/settings → 👑 Boss → 🌐`. Spanish Pochi is sweet, neutral Latin American and speaks *de tú* ("listo tu videito, estrellita… un graciecitas y me haces el día"); the Spanish Concierge speaks *de usted*. Every line is written by hand, and her Telegram profile and `/` menu follow along.

### In any chat

In any Telegram chat, even a group Pochi isn't part of, type `@`, her username and a link. Choose **🎬 Send this video** or **🎧 Just the sound**, and she posts it right there. Only her friends can do this.

## What she can download

| Site | What comes back |
|---|---|
| **TikTok** | Videos and photo slideshows, optionally with the song |
| **Instagram** | Posts, reels, carousels and stories |
| **X** | Videos, GIFs and photos |
| **Reddit** | Videos, images and galleries |
| **YouTube** | Videos and Shorts |
| **Facebook** | Videos and reels |
| **Twitch and Kick** | Clips, and live streams with `/live` |
| **Other live sites** | `/live` tries them too, through a second recorder *(experimental)* |
| **4chan** | Thread media *(she downloads it with visible disgust)* |
| **Everything else** | Hundreds of other sites; for unknown pages she reads the page herself and finds the video |

Albums arrive as albums. Each file carries a tidy caption, *who posted it, then what they said*, and a neutral file name such as `POCHI6V0HNZ.mp4`, so nothing points back to the original post.

## Commands

| Command | What it does | Example |
|---|---|---|
| *a link* | Downloads it | `https://vm.tiktok.com/…` |
| `/audio` | Just the sound, as an MP3 | `/audio https://youtu.be/…` |
| `/live` | Records a live stream: up to 3:30, or 45 minutes with 🚀 Big files | `/live https://twitch.tv/… 10:00` |
| `/trim` | Cuts a video you send or reply to | `/trim 0:10-0:45` · `/trim exact 0:10-0:45` |
| `/convert` | Turns a video into an MP4 that plays everywhere | `/convert` |
| `/subs` | Adds your own `.srt` file to a video | `/subs` · `/subs +2` · `/subs -1` |
| `/settings` | Pick a vibe, or choose things one by one | |
| `/info` · `/status` | Your statistics · the queue | |
| `/help` | A short guide by topic | |

`/trim`, `/convert` and `/audio` work three ways: in the video's caption, as a reply to it, or as the comment when forwarding it.

## Optional features

Pochi is complete without any of these. The boss enables them when wanted.

| Feature | What it adds | How to enable |
|---|---|---|
| 🚀 **Big files** | Files up to **2 GB** instead of 50 MB, and lives up to 45 minutes (sent in parts when larger). Short videos are still made WhatsApp-friendly | `/settings → 👑 Boss → 🚀`, with two values from my.telegram.org. The first setup builds Telegram's own server on the Pi (30–60 minutes) |
| 🏴‍☠️ **Torrents** | Send a magnet link; the torrent runs on [Seedr](https://www.seedr.cc)'s servers, never on your home connection. Pick the files, receive them, and Seedr is cleaned up afterwards. The same torrent with the same files and subtitle setting comes back instantly from Telegram's copy. Torrents have their own slow lane, so everyday links never wait | `/seedr`, then a token from Seedr's site. Boss only by default; can be opened to everyone |
| 💬 **Subtitles** | Uses subtitles already inside a video or torrent (Latin American Spanish and Brazilian Portuguese first), or finds them on OpenSubtitles by the video's fingerprint. Sent as a file or burned in | `/opensubs`, with a free API key (5 a day) and an optional free account (20 a day) |
| 🧠 **AI phrases** | A small language model on the Pi writes fresh lines for Pochi once a day, while she is idle. Every line is checked (her style, her emoji, her spelling, English only, nothing crude) before she may use it; it rests while she speaks Spanish | `/settings → 👑 Boss → 🧠 AI`. `/phrases` shows, renews or removes them; `/aimodel` tries another model |
| 📢 **Channel sharing** | A 📢 Share button that posts downloads to your Telegram channel | Add Pochi to the channel as an admin, then `/channel` |
| 🍪 **Logged-in sites** | Downloads that need an account (Instagram stories, some X and Reddit media) | Send the site's cookies file to Pochi. Instagram is paced and capped daily to protect the account |
| 🎮 **Discord** | A second home for Pochi, with no downloading there. She fixes link previews silently (tested before posting), runs 🎉 giveaways, and moderates: 🦆 a time-out corner (a private animal thread per person, roles saved and given back), `/kick` `/ban` `/timeout` `/warn` `/purge` with public logs that never name the moderator, a 🛡️ scam guard for hacked accounts, a private edit/delete log, a raid guard, welcomes, and 🔴 live alerts for TikTok, Twitch and Kick | `/discord`, with a bot token from Discord's developer site |
| 📲 **Inline mode** | The `@` trick in any chat | In @BotFather: `/setinline` and `/setinlinefeedback` |

## Privacy and security

Privacy is the first design rule. Every feature is held to it.

- **Invitation only.** Pochi answers only the people the boss lets in.
- **No history.** Links are never stored. Finished jobs are deleted, the cache keeps only a one-way fingerprint of each link, and links are scrubbed from the logs.
- **Quiet logs.** The console shows what happened, never what was downloaded: no links, no user IDs, no torrent names (only a short code such as `#a1b2c3`).
- **Secrets handled with care.** Tokens, keys and passwords sent to Pochi are deleted from the chat immediately, kept in files only the Pi's user can read, and masked in every log line. Backups never include them.
- **Neutral files.** Downloads arrive as `POCHI6V0HNZ.mp4`, never under the original title.
- **Safe links only.** Addresses on private or home networks are refused.
- **At home.** Everything runs on the Pi, including the optional AI. Torrents run on Seedr, never on your connection.
- **This repository holds no personal data.** Tests use invented people and links.

## Looking after Pochi

Everything is done from Telegram. The boss's tools live in `/help → 👑 Boss`.

| Task | How |
|---|---|
| Discord | `/discord` shows how she's doing there, with a 🔌 Disconnect button |
| Invite or remove friends | `/adduser` · `/removeuser` · `/users` |
| Update her | `/update`. Running downloads finish first; a long burn or torrent finishes while everyday links keep flowing |
| Back up and restore | `/backup` (also every Sunday). Send the file back and tap Restore |
| Weekly report | `/report`, also delivered every Sunday with the backup |
| Site health | `/perf`, plus an alert when a site keeps failing or a cookie is about to expire |
| Her look | `/pfp` turns a video into a looping profile picture |
| The console | `pochi-logs` on the Pi |

```
21:54:05  INFO   6V0HNZ  ==> New job: TikTok link from Ana
21:54:17  INFO   6V0HNZ  Uploading 1 file (3.2 MB) to Telegram...
21:54:19  INFO   6V0HNZ  <== Done in 14 s
```

Her download tools update themselves every night without a restart. After a power cut she resumes what was left unfinished.

## Set up your own

You need a Raspberry Pi (a Pi 5 is ideal) and a bot token from @BotFather. On the Pi, as a normal user:

```bash
curl -sSL https://raw.githubusercontent.com/manguitoverde-a11y/Pochi/main/install.sh | bash
```

The installer asks for the bot token and your Telegram ID, offers the optional extras, and does the rest, explaining each step. Running it again is safe: it repairs and updates. Details are in [deploy/README.md](deploy/README.md).

## How she is built

| Part | Choice |
|---|---|
| Language | Python 3.11+, with aiogram 3 for Telegram |
| Downloading | yt-dlp and gallery-dl; streamlink for live streams; her own page reader as a last resort |
| Video and audio | ffmpeg: copied whenever possible, re-encoded only when a player truly needs it |
| Storage | SQLite |
| Lanes | A main lane for links, a live lane, and a slow lane for torrents and subtitle burns, so nothing long ever blocks something short |
| Disk | A RAM disk for everyday work, sparing the SD card; long jobs use the SD card |
| AI | Ollama on the Pi, with every line checked before use |
| Buttons | One rule for every button: it stays, or it leaves after a set time. Timers are saved, so a restart never leaves one behind |
| Quality | More than 1,200 automated tests, run on GitHub for every change (Python 3.11 and 3.13) |

## Roadmap

What has been built, what has been fixed, and what comes next lives in **[ROADMAP.md](ROADMAP.md)**.

## About this project

**Mango** ([manguitoverde-a11y](https://github.com/manguitoverde-a11y)) created Pochi: her look, her personality and every feature. Mango tests every change on the real Pi, with real friends, before it is called done. The code was written together with Claude.

Pochi is a personal project, shared in the hope that it inspires others to bring something fun and personal to their own Raspberry Pi. Take what you like, make her yours, and give her a personality of your own.

Pochi is released under the [MIT License](LICENSE): free to use, change and share, as long as the copyright notice stays.

*Please use Pochi responsibly: respect the terms of the sites you download from, the people who made what you save, and the copyright laws where you live.*
