"""Pochi's own customer service: questions about what she does get a written answer, in her voice.

No AI here on purpose: these answers are always right, always in character, and cost the Pi nothing.
Questions are matched by words (English and Spanish). Topics are checked in order, most specific first,
so "tiktok slideshow has no music" is about TikTok music and not about /audio."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Sizes:
    """What she can send and edit right now ('50 MB', or '2 GB' with Big files on)."""
    send: str
    edit: str


@dataclass(frozen=True)
class Topic:
    name: str
    words: str          # a regex on the plain text (lowercase, no accents)
    pochi: str
    normal: str         # the Concierge

    def answer(self, persona: str, sizes: Sizes) -> str:
        text = self.normal if persona == "normal" else self.pochi
        return text.format(send=sizes.send, edit=sizes.edit)


TOPICS = (
    Topic("tiktok_music",
          r"(tiktok|slideshow|carrusel|slides?\b).*(music|musica|song|cancion|sonido|sound)"
          r"|(music|musica|song|cancion).*(tiktok|slideshow|carrusel)",
          "🎵 tiktok photo slideshows come without the song, unless u turn on 🎵 TikTok music in /settings~ "
          "then the song comes too ✨",
          "🎵 TikTok photo slideshows arrive without their song. Turn on 🎵 TikTok music in /settings "
          "and the song comes along."),
    Topic("torrents", r"torrent|magnet|seedr",
          "🏴‍☠️ send me a magnet link and i grab it through Seedr, so ur home stays hidden~ when it's done i show "
          "u the files to pick 💕 (if the boss turned torrents on for everyone)",
          "🏴‍☠️ Send a magnet link and I'll fetch it through Seedr, so your home connection stays out of it. "
          "When it's ready you choose which files to send. Available if the boss has enabled torrents for "
          "everyone."),
    Topic("subtitles", r"subtit|subs\b|\.srt|captions? (on|in|to)",
          "💬 torrent movies come with a 💬 Find subtitles button (pick ur language in /settings)~ got ur own "
          ".srt? send it as a reply to the video with /subs as its caption and i burn them in ✨ off a bit? "
          "/subs +2 or /subs -1 💕",
          "💬 Torrent movies come with a 💬 Find subtitles button (choose your language in /settings). With "
          "your own .srt, send it as a reply to the video with /subs as its caption and I'll burn them in. "
          "Off by a little? /subs +2 or /subs -1."),
    Topic("whatsapp", r"whatsapp|\bwhats\b|\bwa\b",
          "📱 whatsapp won't play big videos in the chat~ in whatsapp tap 📎 Attach → Document and pick the video. "
          "ur friends download it, then it plays 💕",
          "📱 WhatsApp won't play large videos in the chat. In WhatsApp, tap 📎 Attach → Document and choose "
          "the video. Your friends download it, and then it plays."),
    Topic("instagram",
          r"(instagram|\binsta\b|\big\b).*(limit|how many|cuant|al dia|por dia|per day|a day)"
          r"|(limit|cuant)\w*.*(instagram|\binsta\b)",
          "📸 instagram gets grumpy if i download too fast, so the boss sets a daily limit and i space the links "
          "out~ /status shows how many are left today 💕",
          "📸 Instagram dislikes being rushed, so the boss sets a daily limit and I space the links out. "
          "/status shows how many remain today."),
    Topic("delete_link", r"(delete|remove|borr|elimin|quit)\w*\s+(my\s+|mi\s+|mis\s+|el\s+|the\s+|los\s+)?"
                         r"(links?|enlaces?|urls?)\b",
          "🧹 yep!! /settings → 🧹 Delete my link. while it's on (it starts on), ur link disappears once the "
          "video arrives, so the chat stays clean 💕 tap again for 🔗: still gone, but tucked in the caption. "
          "if one fails, ur link waits inside my note so u can retry",
          "🧹 Certainly. /settings → 🧹 Delete my link. While it's on (it starts on), your link is removed "
          "once the video arrives. Tap again for 🔗: removed, but kept in the video's caption. "
          "If a download fails, your link is kept inside my note so you can try again."),
    Topic("privacy", r"privac|\b(save|store|keep|log|track|guard)\w*\s+(my|mis|mi)\b|\bdatos\b|\bseguro\b",
          "🔒 i never save ur links, only which site it was, for the stats~ files are deleted from the Pi once "
          "they're sent 💕",
          "🔒 Your links are never kept, only the name of the site, for the statistics. Files are deleted "
          "from the Pi once delivered."),
    Topic("blur", r"blur|spoiler|difumin|borros|desenfo|censur|\bhide\b|ocult",
          "🌫️ blur is in /settings~ tap 🌫️ Spoiler blur to pick: ⚪ never, 🟢 always, or 🕵️‍♀️ per video "
          "(a Blur button under each download for 1 minute) 💕",
          "🌫️ Blurring lives in /settings, under 🌫️ Spoiler blur: ⚪ never, 🟢 always, or 🕵️‍♀️ per video, "
          "which places a Blur button under each download for one minute."),
    Topic("milestones", r"milestone|\bhitos?\b|\blogros?\b|celebra|\bpart(y|ies)\b|fiesta|confetti",
          "🎉 milestones are little parties when u reach 10, 50, 100, 250, 500, 1,000 downloads and beyond~ "
          "turn them off in /settings → 🎉 Milestones if u want 💖",
          "🎉 Milestones are a short note of celebration at 10, 50, 100, 250, 500, 1,000 downloads and "
          "beyond. They can be turned off in /settings → 🎉 Milestones."),
    Topic("concierge", r"concierge|personalit|personalidad|\bvoices?\b|\bvoz\b|formal|\btone\b|\btono\b",
          "🎩 the concierge is my calm, fancy voice~ same me, just formal. turn it on or off in /settings ✨",
          "🎩 The Concierge is the calm, formal voice you're reading now. It changes the tone only. "
          "Switch it in /settings."),
    Topic("inline", r"inline|(other|another|any|otros?|cualquier)\s+chats?|\bgroups?\b|\bgrupos?\b",
          "✨ in any chat, type @ and my name, a space, then paste a link~ pick what u want and i post it right "
          "there 💕",
          "✨ In any chat, type @ followed by my name, a space, and a link. Choose a result and I'll post it "
          "right there."),
    Topic("share", r"\bshar|compart|channel|\bcanal",
          "📢 if the boss linked a channel, a Share button shows under ur downloads for 30 seconds~ tap it and "
          "i post the same video there, no re-download ✨",
          "📢 When the boss has linked a channel, a Share button appears under your downloads for 30 seconds. "
          "Tap it and I'll post the same file there."),
    Topic("live", r"\blive\b|stream|en vivo|directo|transmision|\bgrab(ar|a|as)\b",
          "🔴 /live + a stream link and i'll record up to 3:30 of it (45 min with 🚀 big files)~ want less? /live link 1:00. done early? "
          "tap ⏹ Stop and send (or /livestop) 💕",
          "🔴 /live with a stream link records up to 3:30 (45 minutes with 🚀 Big files). For less, add a time: /live link 1:00. "
          "To finish early, tap ⏹ Stop and send (or send /livestop)."),
    Topic("trim", r"\btrim|\bcut|cort(ar|o|a)\b|recort",
          "✂️ put /trim 0:10-0:45 in the video's caption (or reply to the video with it) and i cut that part "
          "fast~ need it perfect? /trim exact 0:10-0:45 ✨ videos up to {edit}",
          "✂️ Put /trim 0:10-0:45 in the video's caption, or reply to the video with it. For a frame-perfect "
          "cut, use /trim exact 0:10-0:45. Videos up to {edit}."),
    Topic("convert", r"convert|conviert|\bmp4\b|format",
          "🔄 send the video with /convert as the caption (or reply /convert to it) and i make it a normal mp4 "
          "that plays everywhere~ up to {edit} 💕",
          "🔄 Send the video with /convert as its caption, or reply /convert to it, and I'll return a standard "
          "MP4. Videos up to {edit}."),
    Topic("audio", r"\baudio|mp3|\bsound|sonido|\bsongs?\b|cancion",
          "🎧 /audio + a link gives u just the sound as an mp3~ or reply /audio to a video u already have ✨",
          "🎧 /audio with a link returns only the sound, as an MP3. You may also reply /audio to a video "
          "you already have."),
    Topic("big", r"\bbig|large|\bsize|tamano|grande|pesad|\bmb\b|\bgb\b|maxim|\bmax\b|heavy",
          "📏 i can send videos up to {send}~ if one is too big, i pick a smaller quality or squish it to fit "
          "(can take a few minutes) 💕",
          "📏 I can send videos up to {send}. When one is larger, I choose a smaller quality or tailor it "
          "to fit, which can take a few minutes."),
    Topic("photos", r"photo|\bfotos?\b|album|picture|imagen|image",
          "🖼️ yep!! send a post link and i grab all its photos and videos, albums too~ 💕",
          "🖼️ Certainly. Send a post link and I'll return all of its photos and videos, albums included."),
    Topic("stats", r"\bstats?\b|estadistic|/info|\b(my|mi)\s+info|cuantos videos|how many (videos|downloads)",
          "📊 send /info to see ur stats~ how many things u've downloaded and more ✨",
          "📊 /info shows your statistics, including how much you've downloaded."),
    Topic("vanish", r"disappear|vanish|desaparec|se borran|get deleted|go away",
          "🧹 my answers and ur commands vanish after a minute to keep our chat tidy~ ur downloads stay "
          "forever 💕",
          "🧹 Commands and my replies disappear after a minute to keep the chat tidy. Your downloads stay."),
    Topic("queue", r"taking|so long|\bslow|\bwait|queue|stuck|lento|tarda|\bcola\b|espera|demora",
          "⏳ send /status to see the line rn~ big videos take longer cuz i squish them, and instagram links wait "
          "their turn so the account stays safe 💕",
          "⏳ /status shows the queue. Large videos take longer to tailor, and Instagram links wait their turn "
          "to keep the account safe."),
    Topic("failed", r"fail|error|(didn.?t|doesn.?t|not|won.?t)\s+work|no funcion|fallo|no sirve|"
                    r"no (se )?(baja|descarga)|broken",
          "💔 sometimes a post is private, deleted, or needs a login i don't have~ try again in a bit, and if it "
          "keeps failing, tell the boss 🥺",
          "💔 Some posts are private, deleted, or need a login I don't have. Please try again later, and if it "
          "keeps failing, let the boss know."),
    Topic("sites", r"\bsites?\b|websites?|support|sitios|paginas|which apps|que apps",
          "🔗 tiktok, instagram (posts, reels, stories), x, reddit, youtube, facebook, twitch clips, 4chan and "
          "lots more~ just send the link and i'll try 💕",
          "🔗 TikTok, Instagram (posts, reels, stories), X, Reddit, YouTube, Facebook, Twitch clips, 4chan and "
          "many more. Send the link and I'll see to it."),
    Topic("settings", r"setting|ajustes|configura|options|opciones|preferenc",
          "⚙️ send /settings and tap any switch~ a little pop-up tells u what it does 💖",
          "⚙️ Send /settings and tap any switch. A short note explains what each one does."),
    Topic("about", r"what can you do|what do you do|who are you|what are you|how do you work|que haces|"
                   r"quien eres|que eres|que puedes|como funcionas",
          "💖 i'm pochi!! send me a link and i bring the video or photos right here~ i can also trim, convert, "
          "grab audio and record lives. tap /help for everything ✨",
          "💖 I'm Pochi. Send me a link and I'll bring the video or photos right here. I can also trim, convert, "
          "extract audio and record live streams. /help lists everything."),
)
_COMPILED = [(t, re.compile(t.words)) for t in TOPICS]

_QUESTION = re.compile(r"\?|^(how|what|why|where|when|who|which|can|could|do|does|is|are|will|como|que|"
                       r"por que|porque|donde|cuando|quien|cual|cuanto|puedes|puedo|se puede)\b")


def plain(text: str) -> str:
    """Lowercase, no accents, one space: 'Cómo  Difumino' -> 'como difumino'."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text.lower()).strip()


def match(text: str) -> Topic | None:
    t = plain(text)
    if not t:
        return None
    for topic, words in _COMPILED:
        if words.search(t):
            return topic
    return None


def answer(text: str, persona: str, sizes: Sizes) -> str | None:
    topic = match(text)
    return topic.answer(persona, sizes) if topic else None


_THANKS = re.compile(r"(?<![a-z])(thanks|thank (u|you)|thx|ty|tysm|tyvm|gracias|grax|ily|love (u|you)|te amo|"
                     r"muchas gracias)(?![a-z])")


def is_thanks(text: str) -> bool:
    """'thanks!', 'ty', 'gracias pochi', 'ily' -> she gets flustered."""
    t = plain(text)
    return bool(_THANKS.search(t)) and "http" not in t


def is_question(text: str) -> bool:
    """A question she can't answer gets "i don't know that one", not the send-me-a-link nudge."""
    return bool(_QUESTION.search(plain(text)))


def _size(n: int) -> str:
    return f"{n / 1e9:.1f} GB" if n >= 1e9 else f"{round(n / 1e6)} MB"


def sizes_for(settings) -> Sizes:
    return Sizes(send=_size(settings.max_upload_bytes), edit=_size(settings.max_download_bytes))
