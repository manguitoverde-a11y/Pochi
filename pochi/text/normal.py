"""The Concierge (🎩 in /settings): calm, courteous and understated, like the night manager of a very good
hotel. Short complete sentences, no slang, no cute talk, the occasional dry remark. Same names and
{placeholders} as pochi.py. (Its key is still "normal": that's what people's saved setting says.)"""
from __future__ import annotations

# --- status message (edited in place while a job runs) ---------------------------------------------
QUEUED = (
    "🕒 You're #{pos} in line. I'll be with you shortly.",
    "🕒 #{pos} in line. Thank you for waiting.",
    "🕒 You're #{pos} in line. It won't be long.",
)
QUEUED_IG_AT = ("🕒 #{pos} in line. Instagram has asked for a pause; your link is safe with me and should "
                "arrive around {time}.")
QUEUED_EXACT = "✂️ #{pos} in line. Exact cuts take a little longer. Thank you for your patience."
DOWNLOADING = (
    "⬇️ One moment. I'm retrieving it now.",
    "⬇️ Retrieving it for you now.",
    "⬇️ Right away. Collecting it as we speak.",
)
PROCESSING = (
    "⚙️ Preparing it so it plays everywhere.",
    "⚙️ A few finishing touches, and it's yours.",
    "⚙️ Making sure it plays properly on any phone.",
)
COMPRESSING = (
    "📦 A generous piece. I'm tailoring it to fit 50 MB; this may take a few minutes.",
    "📦 It's a little large. Taking it in to fit 50 MB; a few minutes, if you'd be so kind.",
    "📦 Tailoring it to fit 50 MB. Fine work takes a few minutes.",
)
SENDING = (
    "📤 Your video, on its way.",
    "📤 Here it comes, as requested.",
    "📤 Delivering it to you now.",
)
WORKING = (
    "⏳ Attending to it now.",
    "⏳ It's in hand.",
    "⏳ Seeing to it personally.",
)
FAILED_PREFIX = "❌ "
FAILED_LINK = "🔗 Your link, should you wish to try again"     # 🧱 under a failed download: the link itself, tucked in
SOURCE_LINK = "🔗 Source"     # 🔗 Delete my link → tuck it in the caption

# --- why a job failed ------------------------------------------------------------------------------
UNSUPPORTED = (
    "I'm afraid that site isn't one I can serve.",
    "Regrettably, that site is outside what I offer.",
    "I'm afraid I don't serve that site.",
)
NOT_FOUND = (
    "I'm afraid there's nothing at that address. It was deleted, or it's private.",
    "That post is no longer available. Deleted, or kept private.",
    "I called at that address and found no one home. It was deleted, or it's private.",
)
TIMED_OUT = (
    "This took longer than {mins} minutes, so I set it aside. Please try again later.",
    "After {mins} minutes it still wasn't ready. Please try again later.",
    "{mins} minutes, and the site still hadn't obliged. Please try again later.",
)
DOWNLOAD_FAILED = (
    "The retrieval didn't go as planned. Please try again.",
    "That didn't come through, I'm afraid. Another try should do it.",
    "My apologies, the download failed. Please try again.",
)
TOO_BIG = "Regrettably, this file exceeds the {limit} MB limit."
REAL_SIZE = "(This one came to {size}.)"
TOO_BIG_TO_DOWNLOAD = "This video is over {size}. Too large for me to collect, I'm afraid."
TOO_LONG_EVEN_COMPRESSED = "Regrettably, this one won't fit within 50 MB, even tailored. It's simply too long."
UNKNOWN_LENGTH = "It's over {limit} MB and won't say how long it is, so I can't tailor it. My apologies."
COOLING_DOWN = (
    "{site} has asked for a short pause. Please try again in about {wait}.",
    "{site} needs a moment to itself. Try again in about {wait}.",
    "{site} is resting for now. I'd suggest trying again in about {wait}.",
)
SITE_PAUSED = "{site} is unavailable for the moment. The boss has been informed."
PRIVATE_NETWORK = "⚠️ Private and local addresses are off limits, I'm afraid."
BUG = "Something went wrong on my side (reference {job_id}). My apologies."
TELEGRAM_REFUSED = "Telegram declined this file. There's little I can do about it, unfortunately."
RESUMED = "🔄 Pardon the interruption. I'm picking your request back up."
INTERRUPTED = "This request was interrupted twice. Kindly send the link once more."

# --- /trim and /convert ----------------------------------------------------------------------------
TRIM_USAGE = "Use /trim start-end, for example /trim 0:10-0:45"
TRIM_ORDER = "The end time needs to come after the start time."
TRIM_PAST_END = "The video is only {length} long."
NO_VIDEO_TO_EDIT = "Reply to a video (or send one) with /trim or /convert, and I'll see to it."
RECORDING = (
    "🔴 Recording the live stream for you…",
    "🔴 Now recording the stream…",
    "🔴 The stream is being recorded for you…",
)
TRY_LIVE = "That's a live channel. Send /live with the link and I'll record it."
NOT_LIVE = "That channel isn't live at the moment."
LIVE_USAGE = "Send /live with a stream link. Add a time like 1:00 for a shorter clip (max {max})."
NO_AUDIO = "That video has no sound, I'm afraid."
AUDIO_TOO_LONG = "Too long, I'm afraid: even at modest quality the audio won't fit in 50 MB."
SUBS_USAGE = ("💬 Send the subtitle file (.srt) as a reply to the video, with /subs as its caption. "
              "If they're off, /subs +2 moves them later and /subs -1 earlier. It takes about as long as the video.")
AUDIO_USAGE = "Send /audio with a link, or put /audio on a video."
NOT_A_VIDEO = "That file holds no video, I'm afraid."
EDIT_TOO_BIG = "That video is too large. /trim and /convert work on videos up to {limit} MB."

# --- chatting --------------------------------------------------------------------------------------
PRIVATE_BOT = "🔒 My apologies. This service is for members only."
UNKNOWN_COMMAND = "I'm not familiar with {cmd}. /help lists what I offer."
DONT_KNOW = (
    "I'm afraid that's outside my knowledge. I look after downloads. /help lists everything I offer.",
    "That one is beyond my remit, I'm afraid. /help lists everything I offer.",
)
THANKED = ("You're very welcome.", "My pleasure.", "Always glad to help.")
NO_LINK = (
    "🔗 Whenever you're ready, send me a link (or a video with /trim or /convert). /help lists everything.",
    "🔗 A link is all I need (or a video with /trim or /convert). /help lists everything.",
    "🔗 Send me a link and I'll take care of the rest (or a video with /trim or /convert). /help lists everything.",
)
WELCOME = ("👋 Welcome. I'm Pochi, and I'm at your service.\n\n"
           "Send me a link to a video or post and I'll return it to you here.\n"
           "/help lists everything I offer.")
START = ("👋 Good to see you. I'm Pochi.\n"
         "Send me a link and I'll bring the video right back.\n"
         "/help lists everything I offer.")
HELP_PAGES = {
    "home": "👋 Send me a link and I'll bring the video right back.\nPick a topic below.\n\n"
            "🧹 Commands and my replies disappear after a minute. Your downloads stay.",
    "links": "🔗 Links\n"
             "Send a link: TikTok, Instagram, X, Reddit, YouTube, Facebook, Twitch and many more.\n"
             "/audio + link — just the sound, as an MP3\n"
             "/live + link — record a live stream (3:30, or 45 min with 🚀 Big files)\n"
             "   Shorter: /live link 1:00\n"
             "   Done early: tap ⏹ Stop and send (or /livestop)",
    "edit": "✂️ Edit a video (up to 20 MB)\n"
            "Write the command in the video's caption, reply to the video with it, or forward the video "
            "with the command as your comment.\n"
            "/trim 0:10-0:45 — cut a part (fast)\n"
            "/trim exact 0:10-0:45 — frame-perfect cut (slower)\n"
            "/convert — turn it into a normal MP4\n"
            "/audio — just its sound",
    "subs": "💬 Subtitles\n"
            "/subs — reply to a video with the .srt file, and /subs as its caption\n"
            "💬 Find subtitles — a button under torrent movies that finds them for you\n"
            "Language, and 📎 file or 🔥 burned in: /settings → 💬 Subtitles",
    "torrents": "🏴‍☠️ Torrents\n"
                "Send a magnet link. I fetch it through Seedr, never from your home connection.\n"
                "More than one file? You choose which ones first.\n"
                "The boss decides who may use torrents.",
    "you": "🎀 Your things\n"
           "/settings — your options\n"
           "/info — your stats\n"
           "/status — how long the queue is",
    "boss": "👑 Boss\nPick a topic.",
    "people": "👥 People\n"
              "/users — who can use the bot\n"
              "/adduser · /removeuser — let someone in or out\n"
              "/info name — someone's stats (send their old stats.json to add v1 numbers)\n"
              "/channel — where the 📢 Share button posts\n"
              "/zafarrancho — a new Zafarrancho table, with its link\n"
              "/zafarrancho update — get the newest version of the game\n"
              "/zafarrancho partidas — your saved games, in a file",
    "upkeep": "🔧 Upkeep\n"
              "/update — get the newest version (running downloads finish first)\n"
              "/cookies — site logins\n"
              "/seedr · /opensubs — connect torrents 🏴‍☠️ and subtitles 💬\n"
              "/backup — a copy of the data (send it back to restore)\n"
              "/perf — how each site is doing (/perf reddit: one up close) · /report — the week · /wrapped — your card 🎁\n"
              "/phrases — choose which lines are used, message by message\n"
              "/aimodel · /aitest · /aijudge — the 🧠 AI: models, a side-by-side test, its judge",
    "looks": "🎨 Looks\n"
             "/label — give a site its own caption\n"
             "/pfp — my profile picture from a video or photo",
}

# --- progress bar --------------------------------------------------------------------------------
MILESTONE = (
    "🎉 That was your {n}th download with Pochi. A pleasure, as always.",
    "🎉 Your {n}th download with Pochi. Thank you for your continued patronage.",
    "🎉 {n} downloads with Pochi. It's been an honor serving you.",
)
PROGRESS_ON, PROGRESS_OFF = "▰", "▱"   # the progress bar
TIME_LEFT = "{left} left"

# --- sharing to the linked channel ---------------------------------------------------------------
SHARE_BUTTON = '📢 Share'   # short, so it fits beside 🕵️‍♀️ Blur on one line
SHARE_PROMPT = "📢 Share this to {channel}?"
SHARED = "📢 Shared to {channel}. An excellent choice."
SHARED_BUTTON = '✅ Shared'
ALBUM_NOTE = '📢 Share this to {channel}, or blur it?'   # 🔘 under an album: Share and Blur in one note
SHARE_ALREADY = "Already shared."
SHARE_EXPIRED = "This one is too old to share now, I'm afraid."
SHARE_NOT_ALLOWED = "🔒 Only the boss may share to the channel."
SHARE_FAILED = "I couldn't post to the channel. The boss should check the bot's admin rights there."
SHARE_NO_CHANNEL = "📢 No channel is linked at the moment."

SHORT_SITE: dict[str, str] = {}   # the Concierge uses full site names

# --- ⏹ Stop and send / /livestop -------------------------------------------------------
STOPPING = "⏹ Very well. Sending what was recorded so far."
NO_RECORDING = "You're not recording anything at the moment."
STOPPED_EMPTY = "Stopped before anything was recorded. My apologies."

# 🚀 big files
TOO_BIG_EVEN_BIG = "This video is over 2 GB, too large to send. /trim will let me send just a part."
WHATSAPP_BUTTON = "📱 WhatsApp?"
WHATSAPP_INFO = ("Too large to play inside a WhatsApp chat.\n"
                 "In WhatsApp, tap Attach → Document and choose the video. "
                 "Your friends download it, then it plays.")

# 🔄 /update while a link waits in line
UPDATING = "🔄 A brief update is underway. Your link is safe; I'll be back with it shortly."

# 📲 inline mode ("@pochi <link>" in any chat)
INLINE_HINT = "Paste a link after my name."
INLINE_PRIVATE = "🔒 Pochi is private: members only."
INLINE_VIDEO_TITLE = "🎬 Send this video"
INLINE_VIDEO_DESC = "Tap to post it here. I'll retrieve it now."
INLINE_CACHED_DESC = "Already on hand: posts at once."
INLINE_AUDIO_TITLE = "🎧 Just the sound"
INLINE_AUDIO_DESC = "As an MP3"
INLINE_EXPIRED = "⌛ That request has expired. Kindly try again."

# 🕵️‍♀️ per-video blur
BLURRED = "Blurred."
UNBLURRED = "Unblurred."
BLUR_TOO_LATE = "That one can no longer be blurred, I'm afraid."
BLUR_ALBUM = "🕵️‍♀️ Would you like this album blurred?"

# --- /status --------------------------------------------------------------------------------------
STATUS_TITLE = "📋 Status"
STATUS_QUEUE = "Queue: {queued} waiting, {running} in progress"
STATUS_MINE = "Your requests:"
STATUS_MINE_NONE = "Your requests: none"
STATUS_QUEUED = "waiting"
STATUS_RUNNING = "in progress"
STATUS_IG_OK = "Instagram: available · {used}/{budget} today"
STATUS_IG_COOKIES = "Instagram: paused, awaiting new cookies"
STATUS_IG_COOLING = "Instagram: resting\n  until {time} · {used}/{budget} today"
STATUS_IG_BUDGET = "Instagram: daily limit reached\n  back at {time} · {used}/{budget} today"
STATUS_UPTIME = "Uptime: {h}h {m}m"
STATUS_TOOLS = "Versions:"

# --- /info (/stats) -------------------------------------------------------------------------------
INFO_TITLE = "📊 <b>Your statistics</b>"
INFO_TITLE_WHO = "📊 <b>Statistics for {who}</b>"
INFO_ROLE = "👤 <b>Account:</b> {role}"
INFO_ROLE_WHO = "👤 <b>Account:</b> {role}"
INFO_BOSS = "Administrator"
INFO_FRIEND = "Guest"
INFO_FIRST = "🕓 <b>First visit:</b> {when}"
INFO_LAST = "🕒 <b>Last visit:</b> {when}"
INFO_DOWNLOADS = "📦 <b>Downloads:</b> {n}"
INFO_VIDEOS = "🎞️ <b>Videos:</b> {n}"
INFO_IMAGES = "🖼️ <b>Images:</b> {n}"
INFO_BYTES = "💾 <b>Total size:</b> {size}"
INFO_TOP = "🌟 <b>Most used:</b>"
INFO_NONE = "None yet."
INFO_NEVER = "Not yet"

# --- the FAQ: answers to questions about what she does (bot/faq.py matches the question) -------------
FAQ_TIKTOK_MUSIC = '🎵 TikTok photo slideshows arrive without their song. Choose 🔗 Collector in /settings, or turn the song on one by one, and it comes along.'
FAQ_TORRENTS = "🏴\u200d☠️ Send a magnet link and I'll retrieve it through Seedr, so your home connection stays out of it. When it's ready you choose which files to send. Available if the boss has enabled torrents for everyone."
FAQ_SUBTITLES = "💬 Torrent movies come with a Find subtitles button (choose your language in /settings). With your own .srt, send it as a reply to the video with /subs as its caption and I'll burn them in. Off by a little? /subs +2 or /subs -1."
FAQ_WHATSAPP = "📱 WhatsApp won't play large videos in the chat. In WhatsApp, tap 📎 Attach → Document and choose the video. Your friends download it, and then it plays."
FAQ_INSTAGRAM = '📸 Instagram dislikes being rushed, so the boss sets a daily limit and I space the links out. /status shows how many remain today.'
FAQ_DELETE_LINK = "🧹 Certainly. In /settings, 🧼 Clean removes your link once the video arrives (the default), and 🔗 Collector keeps it in the video's caption instead. If a download fails, your link is kept inside my note so you can try again."
FAQ_PRIVACY = '🔒 Your links are never kept, only the name of the site, for the statistics. Files are deleted from the Pi once delivered.'
FAQ_BLUR = '🌫️ Choose 🕵️ Private in /settings and everything arrives blurred. One by one, blur can be never, always, or a Blur button under each download for one minute.'
FAQ_MILESTONES = '🎉 Milestones are a short note of celebration at 10, 50, 100, 250, 500, 1,000 downloads and beyond. They can be turned off in /settings, one by one.'
FAQ_CONCIERGE = "🎩 The Concierge is the calm, formal voice you're reading now. It changes the tone only. Switch it in /settings, one by one."
FAQ_INLINE = "✨ In any chat, type @ followed by my name, a space, and a link. Choose a result and I'll post it right there."
FAQ_SHARE = "📢 When the boss has linked a channel, a Share button appears under your downloads for 30 seconds. Tap it and I'll post the same file there."
FAQ_LIVE = '🔴 /live with a stream link records up to 3:30 (45 minutes with 🚀 Big files). For less, add a time: /live link 1:00. To finish early, tap ⏹ Stop and send (or send /livestop).'
FAQ_TRIM = "✂️ Put /trim 0:10-0:45 in the video's caption, or reply to the video with it. For a frame-perfect cut, use /trim exact 0:10-0:45. Videos up to {edit}."
FAQ_CONVERT = "🔄 Send the video with /convert as its caption, or reply /convert to it, and I'll return a standard MP4. Videos up to {edit}."
FAQ_AUDIO = '🎧 /audio with a link returns only the sound, as an MP3. You may also reply /audio to a video you already have.'
FAQ_BIG = '📏 I can send videos up to {send}. When one is larger, I choose a smaller quality or tailor it to fit, which can take a few minutes.'
FAQ_PHOTOS = "🖼️ Certainly. Send a post link and I'll return all of its photos and videos, albums included."
FAQ_STATS = "📊 /info shows your statistics, including how much you've downloaded."
FAQ_VANISH = '🧹 Commands and my replies disappear after a minute to keep the chat tidy. Your downloads stay.'
FAQ_QUEUE = '⏳ /status shows the queue. Large videos take longer to tailor, and Instagram links wait their turn to keep the account safe.'
FAQ_FAILED = "💔 Some posts are private, deleted, or need a login I don't have. Please try again later, and if it keeps failing, let the boss know."
FAQ_SITES = "🔗 TikTok, Instagram (posts, reels, stories), X, Reddit, YouTube, Facebook, Twitch clips, 4chan and many more. Send the link and I'll see to it."
FAQ_SETTINGS = '⚙️ Send /settings and choose a setup: Clean, Collector or Private. Each can also be chosen one by one.'
FAQ_ABOUT = "💖 I'm Pochi. Send me a link and I'll bring the video or photos right here. I can also trim, convert, extract audio and record live streams. /help lists everything."

# --- buttons and short replies under downloads (plain words, the same for both voices) ------------------
BLUR_BUTTON = "🕵️‍♀️ Blur"
AUDIO_BUTTON = "🎧 Just the audio"
AUDIO_ALREADY = "🎧 Already on it."
AUDIO_GETTING = "🎧 Getting the audio…"
NOT_YOURS = "That video is not yours."
STOP_BUTTON = "⏹ Stop and send"
SUBS_BUTTON = "💬 Find subtitles"
SUBS_PICK = "💬 Find subtitles for:"
SUBS_OLD_BUTTON = "That button is too old, sorry."
SUBS_ALREADY = "💬 Already on it."
SUBS_NOT_CONNECTED = "OpenSubtitles isn't connected yet. Boss: send /opensubs to connect it."
SUBS_LOOKING = "💬 Looking for {lang} subtitles…"
SUBS_NONE = "💬 No {lang} subtitles found for this one. If you have the file, send it with /subs."
SUBS_NONE_SHORT = "No {lang} subtitles found"
SUBS_FAILED_SHORT = "Couldn't get subtitles"
SUBS_FOUND = "💬 Found {lang} subtitles{exact}{left}, getting them ready…"
SUBS_FOUND_SHORT = "Found {lang} subtitles"
SUBS_EXACT = " (made for this exact video)"
SUBS_LEFT = " · {n} left today"
SUBS_LANGS = {"en": "English", "es": "Spanish", "pt": "Portuguese"}

# --- /help's topic buttons ---------------------------------------------------------------------------
HELP_TOPICS = [[("🔗 Links", "links"), ("✂️ Edit videos", "edit")], [("💬 Subtitles", "subs"), ("🏴‍☠️ Torrents", "torrents")],
               [("🎀 Your stuff", "you")]]
BACK = "‹ Back"

# --- 🏴‍☠️ torrents (the picker and its updates; plain words) ------------------------------------
TORRENT = {
    'not_connected': "🏴\u200d☠️ Seedr isn't connected yet. Send /seedr to see how (once, with a token from Seedr's site).",
    'picker_pre': "What should I get? You're choosing before downloading, so only the ticked files use Seedr space.\nTap files to tick them.",
    'picker_ready': 'Ready at Seedr ✅ What should I send?\nTap files to tick them.',
    'picker_zips': '📦 Zips (and rar/7z) get unpacked: I send the videos inside.',
    'picker_auto_subs': '💬 I ticked {lang} subtitles for {n} video(s).',
    'picker_subs': '💬 Ticked subtitles go with their video: burned in, or as a file (/settings → 💬 Style).',
    'picker_showing': '(showing {shown} of {total} files)',
    'just_videos': '🎬 Just the videos',
    'get_selected': '📥 Get selected ({n} · {size})',
    'send_selected': '📥 Send selected ({n})',
    'cancel': '🗑 Cancel',
    'sending_files': 'Sending {n} file(s)… ⏳',
    'too_big_all': 'Everything in it is too big to send on Telegram, so I deleted it from Seedr.',
    'too_big_whole': "This torrent is {whole} in total, and your Seedr has {free} free.\nSeedr always takes the whole torrent, even if you pick fewer files, so it won't fit.\n💡 Look for a smaller one (a single episode instead of the season), or more Seedr space.",
    'got_it_seedr': 'Got it! Sending it to Seedr…',
    'got_it_cached': 'Got it! I already have these, sending them now…',
    'have_it': 'I already have this one, sending it now…',
    'cancelled': 'Cancelled.',
    'cancelled_deleted': 'Cancelled, and deleted from Seedr.',
    'too_many': '🏴\u200d☠️ You already have {n} torrents in line. Send this one when one of them is done.',
    'looking_inside': 'Looking inside the torrent…',
    'to_seedr': 'Sending it to Seedr…',
    'line_pos': "#{pos} in the torrent line (I'll update this)",
    'waiting_space': "Waiting for space on Seedr (another torrent is still there). I'll send it as soon as there's room.",
    'at_seedr_start': "At Seedr: starting… (I'll update this)",
    'at_seedr_pct': 'At Seedr: {pct}%',
    'nothing_ticked': 'Nothing was ticked, so I let it go.',
    'nothing_ticked_deleted': 'Nothing was ticked, so I deleted it from Seedr.',
    'seedr_failed': "Seedr couldn't download it ({why}).",
    'stuck': 'Stuck at {pct}% for 3 hours (not enough people sharing it), so I removed it from Seedr.',
    'dropped': 'Seedr dropped it (removed there, or the link was bad).',
    'tick_first': 'Tick at least one file first.',
    'getting_them': 'Getting them!',
    'sending_videos': 'Sending the videos',
    'sending_short': 'Sending!',
    'cancelled_short': 'Cancelled',
    'old_button': 'That button is old.',
}
TIME_ABOUT_MIN = "about {m} min"
TIME_ABOUT_H = "about {h} h"
TIME_ABOUT_HM = "about {h} h {m} min"
LOOKING = "🔎 Looking…"
OLD_BUTTON = "That button is too old, sorry."

# 🟧 the Reddit line (never mention a pause or a block)
QUEUED_LATER = (
    "🕒 #{pos} in line. Your Reddit link is safe with me and should arrive around {time}.",
    "🕒 Your Reddit link is #{pos} in line. Expect it around {time}.",
)
ALREADY_IN_LINE = (
    "That link is already in line. It's on its way.",
    "I have that one already. No need to send it again.",
)
REDDIT_LINE_FULL = (
    "You already have 3 Reddit links waiting. Please send this one once they arrive.",
    "Three of your Reddit links are already in line. Kindly wait for those first.",
)

# 🎁 Pochi Wrapped (Dec 25)
WRAPPED_TITLE = "Your {year} with Pochi"
WRAPPED_DOWNLOADS = "downloads delivered"
WRAPPED_VIDEOS = "videos"
WRAPPED_PHOTOS = "photos"
WRAPPED_SITES = "your favourite sites"
WRAPPED_DAYS = "days of service"
WRAPPED_STREAK = "days in a row, your best"
WRAPPED_FOOTER = "with my compliments, Pochi"
WRAPPED_CAPTION = (
    "🎄 Merry Christmas. With my compliments, your year with Pochi.",
    "🎁 Your year in review. It has been a pleasure to serve you.",
)
WRAPPED_OPT_OUT = "🙈 Don't send me this"
WRAPPED_OPTED_OUT = "Understood. I won't send it next year."

ZAF_TABLE = ("🃏 Your table is ready.\n\nCode: {code}\n{link}\n\n"
             "Open it first so the table is yours, then share the link.")
ZAF_UPDATING = "🃏 Updating Zafarrancho. One moment, please."
ZAF_UPDATED = "🃏 Zafarrancho is updated and running.\n\n{changes}"
ZAF_SAME = "🃏 Zafarrancho already has the newest version."
ZAF_LOSES = ("🃏 This version changes the cards or the rules.\n\n"
             "Games that would be lost: {n}\nUpdate anyway?")
ZAF_YES = "✅ Update anyway"
ZAF_NO = "✋ Not now"
ZAF_KEPT = "🃏 Very well. Nothing was changed."
ZAF_BY_HAND = "🃏 This update must be done on the Pi. {why}\n\nRun:\n{command}"
ZAF_FIRST_BY_HAND = ("🃏 The game cannot be updated from here yet. Just this once, on the Pi:\n\n"
                     "{command}\n\nAfter that, it can be updated from here.")
ZAF_FAILED = "⚠️ Zafarrancho could not be updated. {why}"
ZAF_UNSURE = ("⚠️ I cannot tell whether Zafarrancho was updated. Please open the game to check. "
              "If it does not open, on the Pi:\n\n{command}")
ZAF_BUSY = "🃏 The update is already in progress."


IG_RESTING = (
    'This post requires an Instagram login, and the account is resting for now. Please try again tomorrow.',
    'Instagram only shows this post to logged-in visitors, and the account is paused for the moment. Please try again later.',
)

STATUS_IG_PAUSED = "⏸️ Instagram account paused\n  (public posts still work)"
ZAF_NOT_INSTALLED = "🃏 Zafarrancho is not installed on this Pi. Please install it first with its instalar.sh."
ZAF_NOT_RUNNING = "🃏 The game is not running. On the Pi:\n\n{command}"
ZAF_OLD_GAME = "🃏 The game cannot create tables yet. Please update it first: /zafarrancho update"
ZAF_BAD_KEY = "🃏 The game did not accept the code for creating tables. Please check datos/clave.txt on the Pi."
ZAF_SAID_NO = "🃏 The game declined {why}. Please try again in a minute."
ZAF_NO_ADDRESS = ("🃏 Table {code} is ready, but the Pi's ts.net address could not be found. "
                  "Please send it once, like this:\n/zafarrancho https://pi.tailnet.ts.net")
ZAF_BAD_ADDRESS = "🃏 That does not look like an address. For example: /zafarrancho https://pi.tailnet.ts.net"
ZAF_SAVED = "🃏 Saved. Send /zafarrancho whenever you would like a table."
ZAF_GAMES = ("🃏 Your saved games: {n}.\n\nThey carry no names and no chat, only the plays. Please "
             "give this file to Claude so the bots can learn.")
ZAF_NO_GAMES = "🃏 There are no saved games yet. They appear once people have played."
ZAF_OLD_FOR_GAMES = "🃏 The game cannot share its saved games yet. Please update it first: /zafarrancho update"
ZAF_GAMES_TOO_BIG = ("🃏 The saved games are too large for Telegram. Please download them from the game's "
                     "Partidas page.")
ZAF_GAMES_PRIVATE = "🃏 Please ask for that in our private chat."

STATUS_IG_STRANGER_ON = "🔓 Without the account: trying"
STATUS_IG_STRANGER_REST = "🔓 Without the account: paused\n  until {time} (account only)"
