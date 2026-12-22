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

    def answer(self, persona: str, sizes: Sizes) -> str:
        """The answer in this voice and the boss's language (text/*.py: FAQ_<NAME>)."""
        from ..text import messages as M
        with M.speaking(persona):
            text = getattr(M, f"FAQ_{self.name.upper()}")
        return text.format(send=sizes.send, edit=sizes.edit)


TOPICS = (
    Topic('tiktok_music', '(tiktok|slideshow|carrusel|slides?\\b).*(music|musica|song|cancion|sonido|sound)|(music|musica|song|cancion).*(tiktok|slideshow|carrusel)'),
    Topic('torrents', 'torrent|magnet|seedr'),
    Topic('subtitles', 'subtit|subs\\b|\\.srt|captions? (on|in|to)'),
    Topic('whatsapp', 'whatsapp|\\bwhats\\b|\\bwa\\b'),
    Topic('instagram', '(instagram|\\binsta\\b|\\big\\b).*(limit|how many|cuant|al dia|por dia|per day|a day)|(limit|cuant)\\w*.*(instagram|\\binsta\\b)'),
    Topic('delete_link', '(delete|remove|borr|elimin|quit)\\w*\\s+(my\\s+|mi\\s+|mis\\s+|el\\s+|the\\s+|los\\s+)?(links?|enlaces?|urls?)\\b'),
    Topic('privacy', 'privac|\\b(save|store|keep|log|track|guard)\\w*\\s+(my|mis|mi)\\b|\\bdatos\\b|\\bseguro\\b'),
    Topic('blur', 'blur|spoiler|difumin|borros|desenfo|censur|\\bhide\\b|ocult'),
    Topic('milestones', 'milestone|\\bhitos?\\b|\\blogros?\\b|celebra|\\bpart(y|ies)\\b|fiesta|confetti'),
    Topic('concierge', 'concierge|personalit|personalidad|\\bvoices?\\b|\\bvoz\\b|formal|\\btone\\b|\\btono\\b'),
    Topic('inline', 'inline|(other|another|any|otros?|cualquier)\\s+chats?|\\bgroups?\\b|\\bgrupos?\\b'),
    Topic('share', '\\bshar|compart|channel|\\bcanal'),
    Topic('live', '\\blive\\b|stream|en vivo|directo|transmision|\\bgrab(ar|a|as)\\b'),
    Topic('trim', '\\btrim|\\bcut|cort(ar|o|a)\\b|recort'),
    Topic('convert', 'convert|conviert|\\bmp4\\b|format'),
    Topic('audio', '\\baudio|mp3|\\bsound|sonido|\\bsongs?\\b|cancion'),
    Topic('big', '\\bbig|large|\\bsize|tamano|grande|pesad|\\bmb\\b|\\bgb\\b|maxim|\\bmax\\b|heavy'),
    Topic('photos', 'photo|\\bfotos?\\b|album|picture|imagen|image'),
    Topic('stats', '\\bstats?\\b|estadistic|/info|\\b(my|mi)\\s+info|cuantos videos|how many (videos|downloads)'),
    Topic('vanish', 'disappear|vanish|desaparec|se borran|get deleted|go away'),
    Topic('queue', 'taking|so long|\\bslow|\\bwait|queue|stuck|lento|tarda|\\bcola\\b|espera|demora'),
    Topic('failed', 'fail|error|(didn.?t|doesn.?t|not|won.?t)\\s+work|no funcion|fallo|no sirve|no (se )?(baja|descarga)|broken'),
    Topic('sites', '\\bsites?\\b|websites?|support|sitios|paginas|which apps|que apps'),
    Topic('settings', 'setting|ajustes|configura|options|opciones|preferenc'),
    Topic('about', 'what can you do|what do you do|who are you|what are you|how do you work|que haces|quien eres|que eres|que puedes|como funcionas'),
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
