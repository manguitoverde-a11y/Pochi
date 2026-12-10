"""Normal: plain, short messages with no character. Same names and {placeholders} as pochi.py."""
from __future__ import annotations

# --- status message (edited in place while a job runs) ---------------------------------------------
QUEUED = "🕒 You're #{pos} in line."
QUEUED_IG = "🕒 #{pos} in line. Instagram starts in about {mins} min."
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
TIMED_OUT = "This took too long and was stopped. Try again later."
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
INTERRUPTED = "This download was interrupted twice. Send the link again."

# --- /trim and /convert ----------------------------------------------------------------------------
TRIM_USAGE = "Use /trim start-end, for example /trim 0:10-0:45"
TRIM_ORDER = "The end time has to be after the start time."
TRIM_PAST_END = "The video is only {length} long."
NO_VIDEO_TO_EDIT = "Reply to a video (or send one) with /trim or /convert."
NOT_A_VIDEO = "That file has no video in it."
EDIT_TOO_BIG = "That video is too big. /trim and /convert work on videos up to {limit} MB."

# --- chatting --------------------------------------------------------------------------------------
PRIVATE_BOT = "🔒 Sorry, this is a private bot."
NO_LINK = "🔗 Send me a link (or a video with /trim or /convert). /help shows everything."
WELCOME = ("👋 Welcome! I'm Pochi, and you can use me now.\n\n"
           "Send me a link to a video or post and I'll send it back to you.\n"
           "Send /help to see everything I can do.")
START_GREETING = "👋 Hi, I'm Pochi. "
HELP = (
    "Send me a link and I'll send back the video or photos.\n\n"
    "Works with YouTube, Instagram (posts, reels, stories), X, TikTok (videos and photo posts), Reddit, "
    "Facebook, Erome, 4chan media and Twitch clips, plus lots of other sites.\n\n"
    "Videos you send me:\n"
    "• /trim 0:10-0:45 — cut a part (fast; may start up to 2 s early)\n"
    "• /trim exact 0:10-0:45 — frame-perfect cut (slower)\n"
    "• /convert — turn any video into a normal MP4\n"
    "Put the command in the video's caption, or reply to the video with it (videos up to 20 MB).\n\n"
    "Telegram lets me send files up to 50 MB. For bigger videos I pick a smaller quality, "
    "or compress them if I have to (that can take a few minutes).\n\n"
    "/settings — your options (personality, TikTok slideshow music, deleting your links)\n"
    "/info — your stats\n"
    "/status — the queue and Instagram status\n"
    "/users, /adduser, /removeuser — admin only: who can use the bot (or just share a contact)\n"
    "/channel — admin only: the channel the Share button posts to\n"
    "/update — admin only: get the newest version from GitHub and restart"
)

# --- /settings --------------------------------------------------------------------------------
SETTINGS_TITLE = "⚙️ Your settings. Tap one to change it:"
PREF_TIKTOK_MUSIC = "Send TikTok slideshow music"
PREF_DELETE_LINK = "Delete my link once it's delivered"
SETTING_SAVED = "Saved."
PERSONA_BUTTON = "🎭 Personality: {name}"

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
