"""🧠 Experimental: a small model writes fresh lines in each personality, a few ahead, only while Pochi is idle.

Every line has to pass the same rules as the saved ones (same {placeholders}, same commands and numbers,
short, no banned words, Pochi in lowercase) or it's thrown away. Messages take an AI line when one is
ready and a saved line otherwise, so nobody ever waits on the model."""
from __future__ import annotations

import asyncio
import collections
import contextlib
import json
import logging
import random
import re
import string
import time
from dataclasses import dataclass

from ..text import messages as M
from ..text.spanish_rules import looks_english
from ..text.spanish_rules import problem as spanish_problem
from .perf import AiPerf, cpu_percent, read_cpu
from .spelling import spanish_speller
from .words import unknown

log = logging.getLogger(__name__)

PERSONAS = ("pochi",)                     # the Concierge keeps its saved lines
SKIP = {"WELCOME", "START"}                # instructions stay exactly as written
DAILY = 3                                  # new lines per message, written once a day
MIX = 0.5                                  # how often a message uses today's AI line instead of a saved one
STRIKES = 3                                # a message the model gets wrong this many times in a row...
REST_S = 6 * 3600                          # ...is left alone this long (it keeps its saved lines meanwhile)
IDLE_S = 5 * 60                            # writes only after this long with no messages or downloads
CHECK_S = 0.5                              # how often a line being written checks if Pochi got busy
LOG_EVERY = 20                             # pochi-logs: a summary every 20 lines written
BANNED = ("fetch", "sniff", "good girl", "good boy", "onii", "paw", "woof", "bark", "🐾", "🐶", "🐕", "🦴", ">_<",
          "http", "www.", "@",
          # flirty, never sexual (a less-censored model can drift)
          "sex", "nude", "naked", "horny", "boob", "daddy", "lick", "moan", "bed with", "🍆", "🍑", "💦", "👅")
NEVER = ("😳", "💋")                       # the boss's call: these two aren't her
BRANDS = r"TikTok|Instagram|YouTube|Reddit|Twitch|Kick|Seedr|Telegram|WhatsApp|OpenSubtitles|VLC|MX Player|Discord|X\b"
MAX_EMOJI = 3                              # so it never looks like confetti soup
_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF]")
_JOINED = re.compile("\u200d[\U0001F000-\U0001FAFF\u2600-\u27BF\u2640\u2642]\ufe0f?")


KAOMOJI = ("ε(´｡•᎑•`)っ", "( ˘͈ ᵕ ˘͈♡)", "(˶ᵔ ᵕ ᵔ˶)", "( ͠° ͟ʖ ͡°)", "(◡ ‿ ◡ .)",
           "(｡•̀ᴗ-)✧", "(≧◡≦)", "(╥﹏╥)", "(ง •̀_•́)ง")


def _no_kaomoji(line: str) -> str:
    for k in KAOMOJI:
        line = line.replace(k, " ")
    return line


def emoji_count(line: str) -> int:
    """Emojis in a line; a joined one (🕵️‍♀️, 🏴‍☠️) counts once, kaomoji (｡•̀ᴗ-)✧ don't count."""
    line = _JOINED.sub("", _no_kaomoji(line))
    return len(_EMOJI.findall(line.replace("\ufe0f", "")))

PROFILES = {
    "pochi": ("You are Pochi: a sweet, flirty online virtual friend, like a playful crush who is happy every time "
              "the person shows up. You tease a little, use pet names (never babe), get flustered when "
              "thanked, and are dramatic about tiny things in a funny way. Always honest and clear when something "
              "goes wrong. Only lowercase, with u, ur, rn, and gen z slang now and then (fr, ngl, lowkey, no cap, "
              "sus, delulu), one at most per message. Pet names: cutie, bestie, sweetie, cutiepie, hun, cupcake, pookie, bae, bby. "
              "Emojis from 😭 💀 🫠 🫶 🥹 💅 🗿 🔥 🤡 🤭 😌 🥺 💕 ✨ 🎀 🧿 (at most 3), and kaomoji like (｡•̀ᴗ-)✧ "
              "(˶ᵔ ᵕ ᵔ˶) ( ˘͈ ᵕ ˘͈♡) ε(´｡•᎑•`)っ (◡ ‿ ◡ .) (╥﹏╥) (ง •̀_•́)ง. Flirty but never sexual, never jealous, never "
              "guilt-tripping, never rude. Never use 😳 or 💋. Never mention pets or dogs. The admin is called the "
              "boss. Write in English; a Japanese word like kawaii or arigatou is fine now and then. Never "
              "Chinese, never any other language."),
    "normal": ("Your style: a refined hotel concierge. Calm, courteous, understated and a little dry. Short, "
               "complete sentences with proper capitalization. No emojis, no slang, no exclamation marks."),
}
PROFILES_ES = {
    "pochi": ("Eres Pochi: una amiga virtual dulce y coqueta, como un crush juguetón que se alegra cada vez que la "
              "persona aparece. Bromeas un poquito, usas apodos cariñosos (lindura, corazón, tesorito, cielito, "
              "bestie), te pones nerviosa cuando te dan las gracias y haces drama gracioso por cosas pequeñitas. "
              "Siempre honesta y clara cuando algo sale mal. Solo minúsculas. Hablas de tú, en español neutro "
              "latinoamericano: nada de modismos de un solo país (ni neta, ni mae, ni pa'). Nunca usas palabras "
              "con género para la persona (ni listo ni lista): habla de las cosas, no de ella. Al admin le dices "
              "patrón. Emojis de 😭 💀 🫠 🫶 🥹 💅 🔥 🤭 😌 🥺 💕 ✨ 🎀 (máximo 3) y kaomoji como (˶ᵔ ᵕ ᵔ˶) "
              "( ˘͈ ᵕ ˘͈♡) ε(´｡•᎑•`)っ. Coqueta pero nunca sexual, nunca celosa, nunca grosera. Nunca 😳 ni 💋. "
              "Nunca menciones mascotas ni perros. Escribe solo en español."),
    "normal": ("Tu estilo: un conserje de hotel refinado. Tranquilo, cortés, discreto. Hablas de usted, con "
               "oraciones cortas y completas, con mayúsculas normales. Sin emojis, sin modismos, sin signos de "
               "exclamación. Escribe solo en español."),
}
BOT_ES = ("Eres un bot privado de Telegram que descarga videos, fotos y audios de los links que te mandan "
          "(TikTok, Instagram, X, Reddit, YouTube y más).")
BOT = ("You are a private Telegram bot that downloads videos, photos and sounds from links people send you "
       "(TikTok, Instagram, X, Reddit, YouTube and more).")


def _fields(text: str) -> set[str]:
    return {f for _, f, _, _ in string.Formatter().parse(text) if f is not None}


_TOKEN = re.compile(r"/[a-z]+|\d+(?::\d+)?(?: ?MB)?")


def must_keep(lines) -> set[str]:
    """Commands and numbers every saved line has ('/live', '3:30', '50 MB'): the AI's line must have them too."""
    sets = [set(_TOKEN.findall(re.sub(r"\{\w+\}", "", l))) for l in lines]
    return set.intersection(*sets) if sets else set()


def _module(persona: str, lang: str):
    return M.VOICES.get((persona, lang)) or M.PERSONAS[persona]


def _pool(persona: str, key: str, lang: str = "en") -> tuple:
    value = getattr(_module(persona, lang), key)
    return value if isinstance(value, tuple) else (value,)


def has_pool(persona: str, key: str, lang: str) -> bool:
    """This message has saved lines to learn from in that language."""
    return isinstance(getattr(_module(persona, lang), key, None), tuple)


spell_es = spanish_speller()   # None without hunspell + a Spanish dictionary (sudo apt install hunspell-es)


def check_line(line: str, persona: str, key: str, lang: str = "en") -> str | None:
    """None if the line may be used, else why not."""
    pool = _pool(persona, key, lang)
    if not line or "\n" in line:
        return "empty or several lines"
    try:
        fields = _fields(line)
    except ValueError:
        return "broken braces"
    if fields != _fields(pool[0]):
        return f"placeholders {sorted(fields)}"
    bare = re.sub(r"\{\w+\}", "", line)
    if len(re.findall(r"[^\W\d_]{2,}", bare)) < 2:
        return "no words, just emoji"
    said = " ".join(re.sub(r"\{\w+\}", "", l) for l in pool)   # "(max {max})": a word her own lines use
    leftover = [f for f in fields if re.search(rf"\b{re.escape(f)}\b", bare, re.I)
                and not re.search(rf"\b{re.escape(f)}\b", said, re.I)]
    if leftover:
        return f"leftover placeholder name {leftover}"
    missing = [t for t in must_keep(pool) if t not in line]
    if missing:
        return f"dropped {missing}"
    if len(line) > max(len(l) for l in pool) + 10:
        return "too long"
    low = line.lower()
    if any(b in low for b in BANNED):
        return "banned word"
    if any(n in line for n in NEVER):
        return "not her emoji"
    if persona == "pochi" and re.search(r"\bbabes?\b", low):
        return "babe"   # the boss's call: cutie, pookie, bae or bby instead
    if emoji_count(line) > MAX_EMOJI:
        return "too many emojis"
    names = r"\{\w+\}|[KMG]B|/\w+" + ("|" + BRANDS if lang == "es" else "")   # Spanish lines may say TikTok
    if persona == "pochi" and re.search(r"[A-ZÁÉÍÓÚÑ]", re.sub(names, "", line)):
        return "pochi writes in lowercase"
    if line in pool:
        return "a copy of a saved line"
    if _GARBLED.search(line):
        return "garbled text"
    if lang == "es":
        return _spanish(line)
    if persona == "pochi":
        if len(re.findall(r"\brn\b", low)) > 1:
            return "too many rn"
        if re.search(r"(?:[!?.]|" + _EMOJI.pattern + r")\W*rn\W*$", line):
            return "stray rn"
        if len(_SLANG.findall(low)) > 1:
            return "too much slang"   # gen z rhythm, not a dictionary of it
    why = _language(line)
    if why is None and persona == "pochi":
        wrong = unknown(line)
        if wrong:
            return f"misspelled {wrong[:3]}"
    return why


def _spanish(line: str) -> str | None:
    why = _language(line, latin_only=True)
    if why:
        return why
    if looks_english(line):
        return "not spanish"
    why = spanish_problem(line)
    if why:
        return why
    if spell_es is not None:
        wrong = spell_es(line)
        if wrong:
            return f"misspelled {wrong[:3]}"
    return None


_SLANG = re.compile(r"\b(?:fr|ngl|lowkey|highkey|no cap|sus|delulu|slay|bussin|periodt|rizz|iykyk|istg|"
                    r"it's giving|ate|bestie vibes)\b")
_GARBLED = re.compile("ðŸ|Ã.|Â.|â€")   # an emoji or accent that went through the wrong encoding


_OTHER_SCRIPTS = re.compile("[\u0370-\u03ff\u0400-\u04ff\u0590-\u05ff\u0600-\u06ff\u0900-\u097f"
                            "\u0e00-\u0e7f\uac00-\ud7af]")


def _language(line: str, latin_only: bool = False) -> str | None:
    """English, with at most a little Japanese (kana) and kaomoji. The model once answered in Chinese."""
    words = re.sub(r"\{\w+\}|/\w+", "", _no_kaomoji(line))   # ε(´｡•᎑•`)っ isn't Greek
    latin = len(re.findall(r"[A-Za-z]", words))
    kana = len(re.findall("[\u3040-\u30ff]", words))
    han = len(re.findall("[\u4e00-\u9fff]", words))
    others = len(_OTHER_SCRIPTS.findall(words))   # kaomoji bits (ᴗ ᗜ ˶) aren't in any of these
    if han and not kana:
        return "chinese"
    if latin_only:
        return "not spanish" if others or kana or latin < 0.6 * (latin + han) else None
    if others or latin < 0.6 * (latin + kana + han):
        return "not english"
    return None


def clean(text: str) -> str:
    """The model's first line, without quotes, 'Message:' labels or any thinking out loud."""
    text = re.sub(r"<think>.*?(</think>|$)", "", text or "", flags=re.S)
    text = re.sub(r"[\u200b\u200c\u2060\ufeff]", "", text)   # invisible characters (emoji joiners stay)
    text = re.sub(r"\u200d{2,}", "\u200d", text)
    text = text.replace("\u2019", "'").replace("\u2018", "'")   # curly apostrophes: "don’t" is one word
    for line in text.splitlines():
        line = line.strip().strip("\"'`“”").strip()
        line = re.sub(r"^(?:[-*•]|\d+[.)])\s*", "", line)
        line = re.sub(r"^(?:message|reply|answer)\s*:\s*", "", line, flags=re.I).strip("\"'`“”").strip()
        if line:
            return re.sub(r"\bpa'(?=\s)", "para", line, flags=re.I)   # never "pa'": not her style
    return ""


_KEEP_CASE = re.compile(r"\{\w+\}|/\w+|\b\d+\s?[KMG]B\b")
_KEEP_CASE_ES = re.compile(_KEEP_CASE.pattern + r"|\b(?:" + BRANDS + r")")


def lowercase(line: str, lang: str = "en") -> str:
    """🔡 Pochi writes in lowercase: fix the model's capitals instead of throwing the line away. Placeholders,
    commands and sizes (50 MB) stay exactly as written; in Spanish, site names (TikTok) too, as in her lines."""
    out, last = [], 0
    for m in (_KEEP_CASE_ES if lang == "es" else _KEEP_CASE).finditer(line):
        out += [line[last:m.start()].lower(), m.group()]
        last = m.end()
    return "".join(out) + line[last:].lower()


def build_prompt(persona: str, key: str, lang: str = "en", rng=random) -> tuple[str, str]:
    """(system, prompt) asking for one new line for a message, in a language, from her saved ones."""
    pool = _pool(persona, key, lang)
    plain = _pool("normal", key, lang)[0]
    examples = rng.sample(pool, min(4, len(pool)))
    keep = sorted(_fields(pool[0])) + sorted(must_keep(pool))
    longest = max(len(l) for l in pool)
    if lang == "es":
        prompt = (f"Lo que significa el mensaje: {plain}\n"
                  "Cómo lo dijiste antes:\n" + "\n".join(f"- {e}" for e in examples) + "\n\n"
                  "Escribe UN mensaje nuevo en español con el mismo significado, en el mismo estilo, distinto de "
                  f"los ejemplos, de {longest} caracteres como máximo."
                  + (f" Copia esto tal cual: {', '.join(keep)}." if keep else "")
                  + " Responde solo con el mensaje.")
        return f"{BOT_ES} {PROFILES_ES[persona]}", prompt
    prompt = (f"What the message means: {plain}\n"
              "How you said it before:\n" + "\n".join(f"- {e}" for e in examples) + "\n\n"
              "Write ONE new message with the same meaning, in the same style, different from the examples, "
              f"at most {longest} characters."
              + (f" Keep these exactly as written: {', '.join(keep)}." if keep else "")
              + " Reply with the message only.")
    return f"{BOT} {PROFILES[persona]}", prompt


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


WRITES_IN = ("en",)   # 🌐 languages her AI writes in. Spanish is off: no model that fits the Pi wrote it well
                      # enough (the boss's /aitest rounds, Dec 2026), so Spanish uses her saved lines only.


class AiLines:
    def __init__(self, engine, personas=PERSONAS, keys=None, clock=time.monotonic, cpu=read_cpu,
                 today=lambda: time.strftime("%Y-%m-%d"), store=None, rng=random.random, wall=time.time):
        self.engine, self.personas, self.clock, self.cpu = engine, tuple(personas), clock, cpu
        self.wall = wall                   # the real time: the quiet timer survives a restart or /update
        self._last_busy: float | None = None
        self._busy_saved = 0.0
        self.today, self.store, self.rng = today, store, rng
        self.day = None                    # the day the lines in self.ready were written
        self.lang = M.language             # 🌐 ...and their language (one language at a time, the boss's)
        self.done_lang = None
        self.done_day = None               # the last day whose batch is finished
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
        self._quiet_until = 0.0            # someone is using Pochi: wait until it's quiet
        self.room = None                   # 💾 async () -> why the model can't load now (low RAM), or None
        self.judging = False               # ⚖️ after the checks, the model judges its own line (the switch turns it on)
        self.rush = False                  # the boss tapped 🔄: write now, chatting doesn't hold it back

    def hold(self, seconds: float) -> None:
        """Don't start new lines for a while."""
        self._quiet_until = max(self._quiet_until, self.clock() + seconds)

    def release(self) -> None:
        """🧪 The test is over: back to writing when Pochi is idle."""
        self._quiet_until = 0.0

    def held(self) -> bool:
        return self.clock() < self._quiet_until

    def take(self, persona: str, key: str) -> str | None:
        if not self.enabled or persona not in self.personas or key not in self.keys:
            return None
        if self.lang != M.language or M.language not in WRITES_IN:   # 🌐 only in the language they were written in
            return None
        q = self.ready.get((persona, key))
        if not q or self.rng() >= MIX:     # today's lines mix with the saved ones, all day long
            return None
        self.stats.used += 1
        return random.choice(q)

    def clear(self) -> None:
        self.ready.clear()
        self.day = self.done_day = None    # switched back on: a fresh batch

    def count(self) -> int:
        return sum(len(q) for q in self.ready.values())

    async def _save(self) -> None:
        if self.store is not None:
            with contextlib.suppress(Exception):
                await self.store.kv_set("ai_lines", json.dumps(
                    {"day": self.day, "lang": self.lang,
                     "lines": [[p, k, list(q)] for (p, k), q in self.ready.items() if q]}))

    async def refresh(self) -> None:
        """🔄 The boss wants new ones: today's go, and the writer starts again as soon as Pochi is free."""
        self.ready.clear()
        self._strikes.clear()
        self._resting.clear()
        self.done_day = None
        self._quiet_until = 0.0
        self.rush = True
        await self._save()
        log.info("AI: the boss asked for new lines; writing a fresh batch when Pochi is free")

    async def remove_all(self) -> None:
        """🗑 Back to the saved lines until tomorrow."""
        self.ready.clear()
        self.done_day = self.day = self.today()
        self.done_lang = self.lang = M.language
        self.rush = False
        await self._save()
        log.info("AI: the boss removed today's lines; saved lines only until tomorrow")

    def due(self) -> bool:
        """Today's batch, in Pochi's language, isn't finished yet."""
        if M.language not in WRITES_IN:
            return False
        return (self.done_day, self.done_lang) != (self.today(), M.language)

    def _start_day(self) -> None:
        if self.day != self.today() or self.lang != M.language:   # a new day or language: a fresh batch
            self.lang = M.language
            self.ready.clear()
            self._strikes.clear()
            self._resting.clear()
            self.day = self.today()

    async def finish_day(self) -> None:
        """Every message has its lines for today: save them, then the model sleeps until tomorrow."""
        self.done_day = self.day = self.today()
        self.done_lang = self.lang
        self.rush = False
        kept = self.count()
        await self._save()
        log.info("AI: today's lines are ready (%d), next batch tomorrow", kept)
        with contextlib.suppress(Exception):
            await self.engine.unload()     # its RAM comes back until tomorrow

    async def load(self) -> None:
        """At startup: today's lines from before a restart, so the batch isn't written twice."""
        if self.store is None:
            return
        with contextlib.suppress(Exception):   # ⏱️ only what's left of the quiet time from before the restart
            left = IDLE_S - (self.wall() - float(await self.store.kv_get("ai_last_busy") or "-inf"))
            if left > 0:
                self.hold(left)
        with contextlib.suppress(Exception):
            data = json.loads(await self.store.kv_get("ai_lines") or "{}")
            if data.get("day") == self.today():
                for p, k, lines in data.get("lines", []):
                    self.ready[(p, k)] = collections.deque(lines)
                self.done_day = self.day = data["day"]
                self.done_lang = self.lang = data.get("lang", "en")

    def _wanted(self) -> tuple[str, str] | None:
        slots = [(p, k) for p in self.personas for k in self.keys if has_pool(p, k, self.lang)]
        now = self.clock()
        for i in range(len(slots)):
            slot = slots[(self._next + i) % len(slots)]
            if self._resting.get(slot, 0) > now:
                continue
            if len(self.ready[slot]) < DAILY:
                self._next = (self._next + i + 1) % len(slots)
                return slot
        return None

    async def fill_once(self) -> bool:
        """Write one line for whichever message needs one most. False when every message has enough."""
        self._start_day()
        slot = self._wanted()
        if slot is None:
            return False
        if self.room is not None:
            short = await self.room()
            if short:   # 💾 the Pi needs its memory: try again in half an hour
                if not self.held():
                    log.info("AI: waiting, %s", short)
                self.hold(30 * 60)
                return False
        persona, key = slot
        lang = self.lang
        system, prompt = build_prompt(persona, key, lang)
        t0, c0 = self.clock(), self.cpu()
        out = clean(await self.engine.generate(prompt, system=system, max_tokens=60))
        if persona == "pochi":
            out = lowercase(out, lang)
        took, cpu = self.clock() - t0, cpu_percent(c0, self.cpu())
        self.stats.seconds += took
        self.perf.record("lines", took, cpu)
        why = await asyncio.to_thread(check_line, out, persona, key, lang)   # hunspell runs outside the loop
        if why is None and self.judging:   # ⚖️ well formed: does it also make sense?
            from .judge import judge
            why = await judge(self.engine, out, persona, key, lang)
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

    def poke(self) -> None:
        """Someone is using Pochi: no writing until things are quiet again for IDLE_S (not while the boss's
        🔄 batch is being written: then only downloads pause it)."""
        if not self.rush:
            self.hold(IDLE_S)
        self._last_busy = self.wall()
        if self.store is not None and self._last_busy - self._busy_saved >= 30:   # not on every tap
            self._busy_saved = self._last_busy
            with contextlib.suppress(RuntimeError):   # no event loop (some tests): nothing to save into
                asyncio.get_running_loop().create_task(self.save_quiet())

    async def save_quiet(self) -> None:
        """⏱️ When Pochi was last busy, in real time, so a restart doesn't start the quiet timer over."""
        if self.store is not None and self._last_busy is not None:
            with contextlib.suppress(Exception):
                await self.store.kv_set("ai_last_busy", str(self._last_busy))

    async def _write_unless_busy(self, busy) -> bool | None:
        """One line, dropped half-way (None) the moment Pochi gets busy: downloads get the whole Pi."""
        task = asyncio.ensure_future(self.fill_once())
        while not task.done():
            if busy() or self.held():
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError, Exception):
                    await task
                log.info("AI: paused, Pochi is busy (back when it's quiet for %d min)", IDLE_S // 60)
                return None
            await asyncio.wait({task}, timeout=CHECK_S)
        return task.result()

    async def loop(self, stop: asyncio.Event, busy=lambda: False) -> None:
        """While on: keep a couple of fresh lines ready per message, only while Pochi is idle."""
        while not stop.is_set():
            wait = 5.0
            if self.enabled and self.due() and not busy() and not self.held():
                try:
                    wrote = await self._write_unless_busy(busy)
                    if wrote is False:
                        await self.finish_day()
                    wait = 5.0 if wrote is None else 0.5 if wrote else 60.0
                except Exception as e:   # engine stopped, model unloaded mid-call...
                    log.info("AI couldn't write a line (%s); trying again in a minute", e)
                    wait = 60.0
            with contextlib.suppress(asyncio.TimeoutError):
                await asyncio.wait_for(stop.wait(), wait)


def phrases_text(lines: AiLines) -> str:
    """Every AI phrase in use today, by message, as plain text (sent to the boss as a file)."""
    out = [f"AI phrases for {lines.day or 'today'}: {lines.count()}", ""]
    for (persona, key), q in sorted(lines.ready.items()):
        if q:
            out.append(f"[{key}]")
            out += [f"  {line}" for line in q]
            out.append("")
    return "\n".join(out)


def phrases_view(lines: AiLines) -> tuple[str, list]:
    """/phrases for the boss: how many AI phrases are in use, a few of them, and what to do about them."""
    if not lines.enabled:
        return ("🧠 The AI is off, so Pochi only uses her saved phrases.\n"
                "Turn it on in /settings → 👑 Boss → 🧠 AI."), []
    n = lines.count()
    if n:
        some = random.sample([l for q in lines.ready.values() for l in q], min(3, n))
        body = f"{n} in use today, mixed with her saved ones.\n\nA few:\n" + "\n".join(f"• {l}" for l in some)
    else:
        body = "None in use right now: she's using her saved phrases."
    return (f"🧠 AI phrases\n{body}",
            [[("📄 See all", "ph:all")], [("🔄 New ones now", "ph:new")], [("🗑 Remove today's", "ph:del")]])
