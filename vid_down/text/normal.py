"""Normal: plain, short messages with no character. Same names and {placeholders} as pochi.py."""
from __future__ import annotations

# --- status message (edited in place while a job runs) ---------------------------------------------
QUEUED = "🕒 You're #{pos} in line."
QUEUED_IG_AT = "🕒 #{pos} in line. Instagram needs a break; your link is saved and should arrive around {time}."
QUEUED_EXACT = "✂️ #{pos} in line. Exact cuts are slow, hang on."
DOWNLOADING = "⬇️ Downloading..."
PROCESSING = "⚙️ Processing..."
COMPRESSING = "📦 Making it smaller than 50 MB. This can take a few minutes."
SENDING = "📤 Sending..."
WORKING = "⏳ Working on it..."
FAILED_PREFIX = "❌ "

# --- why a job failed ------------------------------------------------------------------------------
UNSUPPORTED = "This link isn't supported."
NOT_FOUND = "That post was deleted or is private."
TIMED_OUT = "This took longer than {mins} minutes and was stopped. Try again later."
DOWNLOAD_FAILED = "The download failed. Try again."
TOO_BIG = "The file is too big. The limit is {limit} MB."
TOO_BIG_TO_DOWNLOAD = "The video is over {size}, too big to download."
TOO_LONG_EVEN_COMPRESSED = "The video is too long to fit under 50 MB, even compressed."
UNKNOWN_LENGTH = "The video is over {limit} MB and its length is unknown, so it can't be compressed."
COOLING_DOWN = "{site} is taking a break. Try again in about {wait}."
SITE_PAUSED = "{site} downloads are paused. The admin has been told."
PRIVATE_NETWORK = "⚠️ Links to private or local networks aren't allowed."
BUG = "Something went wrong on my side (job {job_id})."
TELEGRAM_REFUSED = "Telegram wouldn't accept this file."
RESUMED = "🔄 Pochi restarted. Picking your link back up."
INTERRUPTED = "This download was interrupted twice. Send the link again."

# --- /trim and /convert ----------------------------------------------------------------------------
TRIM_USAGE = "Use /trim start-end, for example /trim 0:10-0:45"
TRIM_ORDER = "The end time has to be after the start time."
TRIM_PAST_END = "The video is only {length} long."
NO_VIDEO_TO_EDIT = "Reply to a video (or send one) with /trim or /convert."
RECORDING = "🔴 Recording the live stream (up to 3:30)…"
TRY_LIVE = "That's a live channel. Send /live with the link to record it."
NOT_LIVE = "That channel isn't live right now."
LIVE_USAGE = "Send /live with a stream link. Add a time like 1:00 for a shorter clip (max 3:30)."
NO_AUDIO = "That video has no sound."
AUDIO_TOO_LONG = "That's too long: even at low quality the audio won't fit in 50 MB."
AUDIO_USAGE = "Send /audio with a link, or put /audio on a video."
NOT_A_VIDEO = "That file has no video in it."
EDIT_TOO_BIG = "That video is too big. /trim and /convert work on videos up to {limit} MB."

# --- chatting --------------------------------------------------------------------------------------
PRIVATE_BOT = "🔒 Sorry, this is a private bot."
UNKNOWN_COMMAND = "I don't know {cmd}. Send /help to see the commands."
NO_LINK = "🔗 Send me a link (or a video with /trim or /convert). /help shows everything."
WELCOME = ("👋 Welcome! I'm Pochi, and you can use me now.\n\n"
           "Send me a link to a video or post and I'll send it back to you.\n"
           "Send /help to see everything I can do.")
START = ("👋 Hi, I'm Pochi.\n"
         "Send me a link and I'll send the video back.\n"
         "Tap /help to see everything I can do.")
HELP = (
    "🔗 Links\n"
    "Send a link and I'll send back the video or photos. Works with TikTok, Instagram (posts, reels, stories), "
    "X, Reddit, YouTube, Facebook, Twitch clips, 4chan and many more sites.\n"
    "/audio + a link — just the sound, as an MP3\n"
    "/live + a stream link — record up to 3:30 of a live stream\n"
    "   Want less? Add a time: /live link 1:00\n"
    "   Done early? Tap ⏹ Stop and send (or send /livestop)\n\n"
    "✂️ Editing videos (up to 20 MB)\n"
    "Put the command in the video's caption, reply to the video with it, or forward the video with the command as your comment:\n"
    "• /trim 0:10-0:45 — cut a part (fast)\n"
    "• /trim exact 0:10-0:45 — frame-perfect cut (slower)\n"
    "• /convert — turn it into a normal MP4\n"
    "• /audio — just its sound, as an MP3\n\n"
    "📏 Big videos\n"
    "Telegram's limit is 50 MB, so I pick a smaller quality or compress the video (this can take a few minutes).\n\n"
    "⚙️ Your things\n"
    "/settings — personality, spoiler blur, TikTok music, deleting your links, milestones\n"
    "/info — your stats · /status — the queue\n\n"
    "🧹 Commands and my replies disappear after a minute to keep the chat tidy. Your downloads stay."
)
HELP_ADMIN = (
    "👑 Admin only\n"
    "/users · /adduser · /removeuser — who can use the bot\n"
    "/info name — someone's stats (send their old stats.json to add their v1 numbers)\n"
    "/channel — where the Share button posts\n"
    "/cookies — site logins · /update — get the newest version\n"
    "/perf — how each site is doing · /report — the week in numbers\n"
    "/label — give a site its own caption\n"
    "/backup — a copy of the data (send it back to restore it)"
)

# --- progress bar --------------------------------------------------------------------------------
MILESTONE = "🎉 That was your {n}th download with Pochi."
PROGRESS_ON, PROGRESS_OFF = "▰", "▱"   # the progress bar

# --- sharing to the linked channel ---------------------------------------------------------------
SHARE_BUTTON = "📢 Share to {channel}"
SHARE_PROMPT = "📢 Share this to {channel}?"
SHARED = "📢 Shared to {channel}."
SHARED_BUTTON = "✅ Shared to {channel}"
SHARE_ALREADY = "Already shared."
SHARE_EXPIRED = "This one is too old to share now."
SHARE_NOT_ALLOWED = "🔒 Only the admin can share to the channel."
SHARE_FAILED = "Couldn't post to the channel. The admin should check the bot's admin rights there."
SHARE_NO_CHANNEL = "📢 No channel is linked right now."

SHORT_SITE: dict[str, str] = {}   # Normal uses full site names

# --- ⏹ Stop and send / /livestop -------------------------------------------------------
STOPPING = "⏹ Stopping. Sending what was recorded so far."
NO_RECORDING = "You're not recording anything right now."
STOPPED_EMPTY = "Stopped before anything was recorded."

# 🚀 big files
TOO_BIG_EVEN_BIG = "The video is over 1.5 GB, too big to send. Try /trim to send just a part."
WHATSAPP_BUTTON = "📱 WhatsApp?"
WHATSAPP_INFO = ("Too big to play inside a WhatsApp chat.\n"
                 "In WhatsApp tap Attach → Document and pick the video. "
                 "Your friends download it, then it plays.")
