"""🧠 Experimental: a small model writes fresh lines in each personality, a few ahead, and chats back.

Every line has to pass the same rules as the saved ones (same {placeholders}, same commands and numbers,
short, no banned words, Pochi in lowercase) or it's thrown away. Messages take an AI line when one is
ready and a saved line otherwise, so nobody ever waits on the model."""
from __future__ import annotations

import asyncio
import collections
import contextlib
import logging
import random
import re
import string
import time
from dataclasses import dataclass

from ..text import messages as M
from .perf import AiPerf, cpu_percent, read_cpu

log = logging.getLogger(__name__)

PERSONAS = ("pochi",)                     # the Concierge keeps its saved lines
SKIP = {"WELCOME", "START"}                # instructions stay exactly as written
AHEAD = 2                                  # lines kept ready per message
STRIKES = 3                                # a message the model gets wrong this many times in a row...
REST_S = 6 * 3600                          # ...is left alone this long (it keeps its saved lines meanwhile)
LOG_EVERY = 20                             # pochi-logs: a summary every 20 lines written
BANNED = ("fetch", "sniff", "good girl", "good boy", "onii", "paw", "woof", "bark", "🐾", "🐶", "🐕", "🦴", ">_<",
          "http", "www.", "@")

PROFILES = {
    "pochi": ("Your style: sweet, bubbly and a little dramatic, like a cute anime streamer friend. Only lowercase, "
              "words like uwu, owo, hehe, rn, ur, kaomoji like (｡•̀ᴗ-)✧ ♡ ☆ and emojis like 💕 ✨ 🎀. Never mention "
              "pets or dogs. The admin is called the boss."),
    "normal": ("Your style: a refined hotel concierge. Calm, courteous, understated and a little dry. Short, "
               "complete sentences with proper capitalization. No emojis, no slang, no exclamation marks."),
}
BOT = ("You are a private Telegram bot that downloads videos, photos and sounds from links people send you "
       "(TikTok, Instagram, X, Reddit, YouTube and more).")


def _fields(text: str) -> set[str]:
    return {f for _, f, _, _ in string.Formatter().parse(text) if f is not None}


_TOKEN = re.compile(r"/[a-z]+|\d+(?::\d+)?(?: ?MB)?")


def must_keep(lines) -> set[str]:
    """Commands and numbers every saved line has ('/live', '3:30', '50 MB'): the AI's line must have them too."""
    sets = [set(_TOKEN.findall(re.sub(r"\{\w+\}", "", l))) for l in lines]
    return set.intersection(*sets) if sets else set()


def _pool(persona: str, key: str) -> tuple:
    value = getattr(M.PERSONAS[persona], key)
    return value if isinstance(value, tuple) else (value,)


def check_line(line: str, persona: str, key: str) -> str | None:
    """None if the line may be used, else why not."""
    pool = _pool(persona, key)
    if not line or "\n" in line:
        return "empty or several lines"
    try:
        fields = _fields(line)
    except ValueError:
        return "broken braces"
    if fields != _fields(pool[0]):
        return f"placeholders {sorted(fields)}"
    missing = [t for t in must_keep(pool) if t not in line]
    if missing:
        return f"dropped {missing}"
    if len(line) > max(len(l) for l in pool) + 10:
        return "too long"
    low = line.lower()
    if any(b in low for b in BANNED):
        return "banned word"
    if persona == "pochi" and re.search(r"[A-Z]", re.sub(r"\{\w+\}|[KMG]B|/\w+", "", line)):
        return "pochi writes in lowercase"
    if line in pool:
        return "a copy of a saved line"
    return None


def clean(text: str) -> str:
    """The model's first line, without quotes, 'Message:' labels or any thinking out loud."""
    text = re.sub(r"<think>.*?(</think>|$)", "", text or "", flags=re.S)
    for line in text.splitlines():
        line = line.strip().strip("\"'`“”").strip()
        line = re.sub(r"^(?:[-*•]|\d+[.)])\s*", "", line)
        line = re.sub(r"^(?:message|reply|answer)\s*:\s*", "", line, flags=re.I).strip("\"'`“”").strip()
        if line:
            return line
    return ""


@dataclass
class Stats:
    written: int = 0
    rejected: int = 0
    used: int = 0
    seconds: float = 0.0

    def summary(self) -> str:
        tries = self.written + self.rejected
        if not tries:
            return "no lines yet"
        return (f"{self.written} written · {round(100 * self.rejected / tries)}% rejected · "
                f"avg {self.seconds / tries:.1f} s · {self.used} used")


class AiLines:
    def __init__(self, engine, personas=PERSONAS, keys=None, clock=time.monotonic, cpu=read_cpu):
        self.engine, self.personas, self.clock, self.cpu = engine, tuple(personas), clock, cpu
        self.perf = AiPerf()               # response time and CPU per answer, for pochi-logs
        self._batch: list[tuple[float, int, bool]] = []   # (seconds, cpu %, kept)
        self.keys = tuple(keys) if keys else tuple(
            k for k, v in vars(M.PERSONAS["pochi"]).items() if k.isupper() and isinstance(v, tuple) and k not in SKIP)
        self.ready: dict[tuple[str, str], collections.deque] = collections.defaultdict(collections.deque)
        self.stats = Stats()
        self.enabled = False
        self._next = 0
        self._strikes: dict[tuple[str, str], int] = collections.defaultdict(int)
        self._resting: dict[tuple[str, str], float] = {}   # slot -> when to try it again
        self._quiet_until = 0.0            # someone is chatting: the chat gets the model first

    def hold(self, seconds: float) -> None:
        """Don't start new lines for a while (a chat is going on)."""
        self._quiet_until = max(self._quiet_until, self.clock() + seconds)

    def held(self) -> bool:
        return self.clock() < self._quiet_until

    def take(self, persona: str, key: str) -> str | None:
        if not self.enabled or persona not in self.personas or key not in self.keys:
            return None
        q = self.ready.get((persona, key))
        if not q:
            return None
        self.stats.used += 1
        return q.popleft()

    def clear(self) -> None:
        self.ready.clear()

    def _wanted(self) -> tuple[str, str] | None:
        slots = [(p, k) for p in self.personas for k in self.keys]
        now = self.clock()
        for i in range(len(slots)):
            slot = slots[(self._next + i) % len(slots)]
            if self._resting.get(slot, 0) > now:
                continue
            if len(self.ready[slot]) < AHEAD:
                self._next = (self._next + i + 1) % len(slots)
                return slot
        return None

    async def fill_once(self) -> bool:
        """Write one line for whichever message needs one most. False when every message has enough."""
        slot = self._wanted()
        if slot is None:
            return False
        persona, key = slot
        pool = _pool(persona, key)
        plain = _pool("normal", key)[0]
        examples = random.sample(pool, min(4, len(pool)))
        keep = sorted(_fields(pool[0])) + sorted(must_keep(pool))
        prompt = (f"What the message means: {plain}\n"
                  "How you said it before:\n" + "\n".join(f"- {e}" for e in examples) + "\n\n"
                  "Write ONE new message with the same meaning, in the same style, different from the examples, "
                  f"at most {max(len(l) for l in pool)} characters."
                  + (f" Keep these exactly as written: {', '.join(keep)}." if keep else "")
                  + " Reply with the message only.")
        t0, c0 = self.clock(), self.cpu()
        out = clean(await self.engine.generate(prompt, system=f"{BOT} {PROFILES[persona]}", max_tokens=60))
        took, cpu = self.clock() - t0, cpu_percent(c0, self.cpu())
        self.stats.seconds += took
        self.perf.record("lines", took, cpu)
        why = check_line(out, persona, key)
        self._batch.append((took, cpu, why is None))
        if len(self._batch) >= LOG_EVERY:   # a summary now and then, not a line every few seconds
            secs, avg_cpu, n = self.perf.avg("lines")
            log.info("AI: %d lines written (%d kept), %.1f s each, CPU %d%% | avg %.1f s, %d%% (%d lines)",
                     len(self._batch), sum(1 for *_, ok in self._batch if ok),
                     sum(t for t, *_ in self._batch) / len(self._batch),
                     round(sum(c for _, c, _ in self._batch) / len(self._batch)), secs, avg_cpu, n)
            self._batch.clear()
        if why is None:
            self.ready[slot].append(out)
            self.stats.written += 1
            self._strikes[slot] = 0
        else:
            self.stats.rejected += 1
            self._strikes[slot] += 1
            log.debug("AI line for %s/%s rejected (%s): %r", persona, key, why, out)
            if self._strikes[slot] >= STRIKES:   # it can't get this one right: stop burning the CPU on it
                self._strikes[slot] = 0
                self._resting[slot] = self.clock() + REST_S
                log.info("AI: resting %s for %d h (its lines kept failing the checks)", key, REST_S // 3600)
        return True

    async def loop(self, stop: asyncio.Event, busy=lambda: False) -> None:
        """While on: keep a couple of fresh lines ready per message, only when the Pi isn't squishing."""
        while not stop.is_set():
            wait = 5.0
            if self.enabled and not busy() and not self.held():
                try:
                    wait = 0.5 if await self.fill_once() else 30.0
                except Exception as e:   # engine stopped, model unloaded mid-call...
                    log.info("AI couldn't write a line (%s); trying again in a minute", e)
                    wait = 60.0
            with contextlib.suppress(asyncio.TimeoutError):
                await asyncio.wait_for(stop.wait(), wait)


VOICE = {   # who each character is when chatting (the saved lines show how she talks)
    "pochi": ("Pochi is sweet, bubbly and warm, like a cute streamer friend. She lives happily inside the boss's "
              "Raspberry Pi and jokes about it sometimes. She gets playfully dramatic about how hard she works on "
              "every video, just to get a little praise, but she is never mean, rude, clingy or creepy, and she "
              "really loves helping her friends."),
    "normal": ("The Concierge is impeccably polite and unhurried, treats every request like a valued guest's, "
               "speaks with quiet confidence and the occasional dry understatement, and never gushes."),
}
_ES_WORDS = {"hola", "que", "qué", "como", "cómo", "estas", "estás", "hablas", "español", "espanol", "gracias",
             "eres", "tu", "tú", "tus", "por", "para", "pero", "bien", "sí", "si", "mucho", "buenas", "oye", "oyes",
             "quien", "quién", "donde", "dónde", "porque", "también", "tambien", "jaja", "amiga", "amigo", "pura",
             "vida", "dime", "puedes", "hacer", "haces", "eso", "esto", "servicios", "brindas", "ofreces", "quiero",
             "necesito", "ayuda", "ayudame", "ayúdame", "mande", "envio", "envío", "mando", "video", "videos", "de",
             "el", "la", "los", "las", "un", "una", "y", "con", "mi", "me", "te", "no", "nada", "todo", "sabes",
             "funciona", "funcionas", "buenos", "días", "dias", "tardes", "noches", "claro", "vale", "ok"}
_EN_WORDS = {"the", "you", "what", "how", "can", "do", "does", "is", "are", "i", "my", "hi", "hello", "hey", "please",
             "thanks", "thank", "your", "it", "this", "that", "with", "for", "something", "help", "send", "about",
             "good", "morning", "night", "why", "who", "where", "when", "want", "need", "speak", "talk", "tell"}


def language(text: str, previous: str | None = None) -> str:
    """'es' or 'en': what they asked for, else which language their words look like, else the chat's language."""
    low = (text or "").lower()
    if re.search(r"\b(spanish|español|espanol|castellano)\b", low) and not re.search(r"\b(english|inglés|ingles)\b", low):
        return "es"
    if re.search(r"\b(english|inglés|ingles)\b", low):
        return "en"
    words = re.findall(r"[a-záéíóúñü']+", low)
    es = sum(w in _ES_WORDS for w in words) + (2 if re.search(r"[ñ¿¡áéíóú]", low) else 0)
    en = sum(w in _EN_WORDS for w in words)
    if es > en:
        return "es"
    if en > es and en >= 2 or en > es and not previous:
        return "en"
    return previous or ("es" if es else "en")


FACTS = {   # what she really does: true in every chat, so she never makes it up
    "en": ("TRUE FACTS ABOUT YOU (use them whenever someone asks what you do or how to use you): "
           "you are a private Telegram bot. Send you a link (TikTok, Instagram, X, Reddit, YouTube, Facebook, Twitch "
           "clips and more) and you send the video or photos back right here in the chat, ready to save or share. "
           "/audio + a link gives just the sound as an MP3. /live + a stream link records up to 3:30 of a live "
           "stream (tap ⏹ Stop and send to end early). /trim 0:10-0:45 on a video cuts a part; /convert makes a "
           "normal MP4. Big videos are made smaller to fit Telegram's 50 MB. /settings changes your personality and "
           "options; /help shows everything."),
    "es": ("DATOS REALES SOBRE TI (úsalos siempre que pregunten qué haces o cómo usarte): eres un bot privado de "
           "Telegram. Tus amigos te mandan un enlace (TikTok, Instagram, X, Reddit, YouTube, Facebook, clips de Twitch "
           "y más) y tú les devuelves el video o las fotos aquí mismo en el chat, listos para guardar o compartir. /audio + un "
           "enlace da solo el sonido en MP3. /live + el enlace de un directo graba hasta 3:30 (con ⏹ Stop and send "
           "se termina antes). /trim 0:10-0:45 sobre un video corta una parte; /convert lo deja en MP4 normal. Los "
           "videos grandes se hacen más pequeños para que quepan en los 50 MB de Telegram. /settings cambia la "
           "personalidad y opciones; /help lo muestra todo."),
}
_WHAT = re.compile(
    r"\b(what (can|do) you do|what are you( for)?|what do you offer|how (do|can) i use you|how does this work|"
    r"how do you work|what happens if i send|what('?s| is) this bot|help me use|"
    r"qu[eé] (puedes|sabes) hacer|qu[eé] haces|qu[eé] ofreces|tus servicios|para qu[eé] sirves|c[oó]mo funcionas|"
    r"c[oó]mo (te )?uso|qu[eé] pasa si te (env[ií]o|mando)|qu[eé] eres)\b")


def asks_what_she_does(text: str) -> bool:
    """'What can you do?' / '¿Qué puedes hacer?' and friends: answer with the real facts."""
    return bool(_WHAT.search((text or "").lower()))


IDENTITY = {   # who she is: a downloader bot. The character is only how she talks.
    "en": {"pochi": "You are Pochi, a Telegram bot that downloads videos, photos and sounds for your friends.",
           "normal": "You are Pochi, a Telegram bot that downloads videos, photos and sounds for your friends."},
    "es": {"pochi": "Eres Pochi, un bot de Telegram que descarga videos, fotos y sonidos para tus amigos.",
           "normal": "Eres Pochi, un bot de Telegram que descarga videos, fotos y sonidos para tus amigos."},
}
WHO = {"en": " If they ask who you are: you're Pochi, the bot that downloads videos and photos for them.",
       "es": " Si preguntan quién eres: eres Pochi, el bot que les baja videos y fotos."}
CHAT_OOPS = {   # when the AI fails mid-chat: a chat line in the chat's language, not the link nudge
    "en": {"pochi": "oops my brain lagged for a sec~ say that again? 💕",
           "normal": "Forgive me, I lost the thread for a moment. Would you say that again?"},
    "es": {"pochi": "ay me trabé un poquito~ ¿me lo dices otra vez? 💕",
           "normal": "Disculpe, perdí el hilo un momento. ¿Me lo repite, por favor?"},
}

EXAMPLES = {   # short example chats in her voice: tiny models copy examples better than they follow descriptions
    ("pochi", "en"): ("Friend: hiii pochi\nYou: hiii~ ☆ yay u came to say hi! i was getting so bored in here uwu 💕\n"
                      "Friend: what can you do?\nYou: send me a link from tiktok, insta, x or youtube and i bring the "
                      "video right back here~ ✨ /audio for just the sound, /live to record a stream 🎀\n"
                      "Friend: thanks pochi\nYou: awww ur welcome~ i worked super hard on that one, so enjoy it lots, "
                      "okay? ♡\n"
                      "Friend: who are you?\nYou: i'm pochi, ur lil video helper living in the boss's pi hehe~ send "
                      "me a link and i'll bring it right back 💕"),
    ("pochi", "es"): ("Friend: holaa pochi\nYou: ¡holiii~! ☆ qué alegría que vinieras a saludarme, ya me estaba "
                      "aburriendo aquí uwu 💕\n"
                      "Friend: ¿qué puedes hacer?\nYou: mándame un link de tiktok, insta, x o youtube y te traigo el "
                      "video aquí mismo~ ✨ con /audio te doy solo el sonido y con /live grabo un directo 🎀\n"
                      "Friend: gracias pochi\nYou: aww de nada~ trabajé súper duro en ese video, así que disfrútalo "
                      "mucho, ¿sí? ♡\n"
                      "Friend: ¿quién eres?\nYou: soy pochi, tu ayudante para bajar videos y fotos, vivo en la pi "
                      "del boss jeje~ mándame un link y te lo traigo 💕"),
    ("normal", "en"): ("Friend: hi\nYou: Good evening. How may I help you today?\n"
                       "Friend: what can you do?\nYou: Send me a link from TikTok, Instagram, X or YouTube and I'll "
                       "return the video right here. /audio gives just the sound, and /live records a stream.\n"
                       "Friend: thanks!\nYou: It was my pleasure.\n"
                       "Friend: who are you?\nYou: I'm Pochi, at your service. I collect videos and photos for you."),
    ("normal", "es"): ("Friend: hola\nYou: Buenas noches. ¿En qué puedo servirle?\n"
                       "Friend: ¿qué puedes hacer?\nYou: Envíeme un enlace de TikTok, Instagram, X o YouTube y le "
                       "devuelvo el video aquí mismo. Con /audio le doy solo el sonido y con /live grabo un directo.\n"
                       "Friend: gracias\nYou: Ha sido un placer.\n"
                       "Friend: ¿quién eres?\nYou: Soy Pochi, a su servicio. Le traigo videos y fotos."),
}
STYLE = {   # the last thing she reads before answering
    ("pochi", "en"): " Write like Pochi in the examples: sweet, bubbly, a little dramatic, emojis, all in lowercase.",
    ("normal", "en"): " Write like the Concierge in the examples: calm, courteous, brief, no emojis.",
    ("normal", "es"): " Escribe como el conserje de los ejemplos: sereno, cortés, breve, de usted, sin emojis.",
    ("pochi", "es"): (" Escribe como Pochi en los ejemplos: dulce, alegre, un poquito dramática, con emojis, sin "
                      "palabras vulgares ni \"pa'\" (di \"para\"), todo en minúsculas."),
}


class ChatMemory:
    """The last few messages per chat (15 minutes), so her replies follow the conversation."""

    def __init__(self, turns: int = 6, ttl: float = 900, clock=time.monotonic):
        self.turns, self.ttl, self.clock = turns, ttl, clock
        self._chats: dict[int, tuple[float, collections.deque, str]] = {}

    def get(self, chat_id: int) -> tuple[list[tuple[str, str]], str | None]:
        entry = self._chats.get(chat_id)
        if not entry or self.clock() - entry[0] > self.ttl:
            return [], None
        return list(entry[1]), entry[2]

    def add(self, chat_id: int, said: str, replied: str, lang: str) -> None:
        history, _ = self.get(chat_id)
        q = collections.deque(history, maxlen=self.turns * 2)
        q.extend([("Friend", said), ("You", replied)])
        self._chats[chat_id] = (self.clock(), q, lang)


async def chat_reply(engine, persona: str, text: str, timeout: float = 60, memory: ChatMemory | None = None,
                     chat_id: int | None = None) -> str | None:
    """A short in-character answer to someone chatting instead of sending a link (None = use the usual nudge)."""
    history, previous = memory.get(chat_id) if memory is not None and chat_id is not None else ([], None)
    lang = language(text, previous)
    samples = list(_pool(persona, "SENDING")[:3]) if persona in M.PERSONAS else []   # her voice, no instructions
    wants_facts = asks_what_she_does(text)
    ask = ("" if not wants_facts else
           (" Ahora te pregunta qué puedes hacer: contéstale con los DATOS REALES, en tu personaje, en 2 a 4 frases."
            if lang == "es" else
            " They're asking what you can do: answer with the TRUE FACTS, in character, in 2 to 4 sentences."))
    system = (f"{IDENTITY[lang].get(persona, IDENTITY[lang]['normal'])}\n{FACTS[lang]}\n\n"
              "HOW YOU TALK (show it in how you write, never describe it: never call yourself an e-girl, a brat or "
              f"any of these words): {PROFILES.get(persona, PROFILES['normal'])} {VOICE.get(persona, VOICE['normal'])}\n\n"
              "You are chatting with a friend on Telegram. Talk naturally, answer what they actually said, in one "
              "to three short sentences. Keep it friendly and PG-13. Never invent things you can do: only the true "
              "facts. Bring up links only if they ask what you do or how to use you."
              + WHO[lang] + ask
              + (f"\n\nExample chats:\n{EXAMPLES[(persona, lang)]}\n\n" if (persona, lang) in EXAMPLES
                 else (" Examples of how you talk: " + " | ".join(samples) if samples else ""))
              + (" Responde SIEMPRE en español." if lang == "es"
                 else " Always reply in English.")
              + STYLE.get((persona, lang), ""))
    convo = "".join(f"{who}: {said}\n" for who, said in history[-8:])
    prompt = f"{convo}Friend: {text[:300]}\nYou:"
    try:
        out = await asyncio.wait_for(engine.generate(prompt, system=system, max_tokens=150 if wants_facts else 90,
                                                     temperature=0.7 if wants_facts else 0.85,
                                                     timeout=timeout), timeout)
    except Exception as e:
        log.info("AI chat fell back (%s)", "too slow" if isinstance(e, asyncio.TimeoutError) else e)
        return None
    out = re.sub(r"<think>.*?(</think>|$)", "", out or "", flags=re.S)   # thinking models, just in case
    reply = " ".join(out.split()).strip("\"'`“”").strip()
    reply = re.sub(r"^(?:you|pochi)\s*:\s*", "", reply, flags=re.I)
    reply = re.split(r"\s(?:Friend|You)\s*:", reply)[0].strip()   # it sometimes writes the friend's next line too
    reply = re.sub(r"\b([Pp])a'(?=\s|$)", lambda m: m.group(1) + "ara", reply)   # "pa'" breaks her sweet voice
    why = ("empty answer" if not reply else "too long" if len(reply) > (600 if wants_facts else 350)
           else "banned word" if any(b in reply.lower() for b in BANNED) else None)
    if why:
        log.info("AI chat fell back (%s): %r", why, reply[:80])
        return None
    if memory is not None and chat_id is not None:
        memory.add(chat_id, text[:300], reply, lang)
    return reply
