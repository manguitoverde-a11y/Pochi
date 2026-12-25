"""🧪 The model bake-off: every model kept on the Pi writes the same messages, in English and Spanish, and the
boss sees what passed, what her checks threw away (and why) and how fast each one was. ⭐ under a line keeps it
in her saved lines for good, in its language (tap again to take it back out)."""
from __future__ import annotations

import asyncio
import json
import math
import logging
import random
import time
import urllib.error
from dataclasses import asdict, dataclass, field

from ..text import messages as M
from .switch import short_model
from .writer import build_prompt, check_line, clean, lowercase

log = logging.getLogger(__name__)
KEYS = ("THANKED", "QUEUED", "WORKING", "SENDING",          # chat, waiting, status...
        "DOWNLOAD_FAILED", "NOT_FOUND", "TOO_BIG", "NO_LINK")   # ...and bad news: 8 different messages
LANG_NAMES = {"en": "English", "es": "Spanish"}
FLAGS = {"en": "🇺🇸", "es": "🇪🇸"}
PERSONA = "pochi"
RESULTS_KV, KEEPERS_KV = "aitest_last", "ai_keepers"
MEMORY_WAITS, MEMORY_WAIT_S = 6, 5   # up to 30 s for the Pi to free the last model's memory
UNUSABLE = ("empty", "broken braces", "placeholders", "dropped", "garbled", "chinese", "not english",
            "not spanish")   # lines that would break a message or speak the wrong language: no ⭐


@dataclass
class Tried:
    lang: str
    key: str
    text: str
    why: str | None   # None: passed every check


@dataclass
class Result:
    model: str
    seconds: float = 0.0
    lines: list[Tried] = field(default_factory=list)
    error: str | None = None


def why_stopped(e: Exception) -> str:
    """Why a model stopped, in Ollama's own words when it gave them (no memory, a model it can't run...)."""
    if isinstance(e, urllib.error.HTTPError):
        try:
            said = json.loads(e.read() or b"{}").get("error", "")
        except (ValueError, OSError, AttributeError):
            said = ""
        return f"Ollama said: {said[:120]}" if said else f"Ollama said: HTTP {e.code}"
    return f"stopped ({type(e).__name__})"


def usable(t: Tried) -> bool:
    return bool(t.text) and (t.why is None or not t.why.startswith(UNUSABLE))


async def run(models, make_engine, keys=KEYS, langs=None, clock=time.monotonic, rng=random,
              room=None, sleep=asyncio.sleep, on_progress=None) -> list[Result]:
    """Each model, one after the other (only one in RAM at a time), in the boss's language only: that's the
    language her lines are written in. room(size) -> why it can't load, or None."""
    langs = langs or (M.language,)
    per_model = len(keys) * len(langs)
    planned, done = per_model * len(models), 0

    async def tick():
        if on_progress is not None:
            await on_progress(done, planned)
    from .ram import why_not
    room = room or why_not
    results = []
    for model in models:
        engine = make_engine(model)
        result = Result(model)
        try:
            if not await engine.has_model():
                result.error = "not on the Pi"
                results.append(result)
                planned -= per_model
                continue
            sizes = await engine.models() if hasattr(engine, "models") else {}
            size = sizes.get(model) or sizes.get(f"{model}:latest") or 0
            too_big = room(size)
            for _ in range(MEMORY_WAITS):   # the last model's memory comes back a few seconds after it unloads
                if not too_big or too_big.startswith("too big"):
                    break
                await sleep(MEMORY_WAIT_S)
                too_big = room(size)
            if too_big:
                result.error = f"🧠 skipped: {too_big}"
                results.append(result)
                planned -= per_model
                continue
            total = 0.0
            for lang in langs:
                for key in keys:
                    system, prompt = build_prompt(PERSONA, key, lang, rng)
                    t0 = clock()
                    out = clean(await engine.generate(prompt, system=system, max_tokens=60, timeout=180))
                    if PERSONA == "pochi":
                        out = lowercase(out, lang)
                    total += clock() - t0
                    why = await asyncio.to_thread(check_line, out, PERSONA, key, lang) if out else "empty"
                    result.lines.append(Tried(lang, key, out, why))
                    done += 1
                    await tick()
            result.seconds = total / max(1, len(result.lines))
        except Exception as e:
            result.error = why_stopped(e)
            log.info("AI test: %s stopped (%s)", short_model(model), type(e).__name__)
        finally:
            try:
                await engine.unload()   # its RAM back before the next one
            except Exception:
                pass
        results.append(result)
    return results


async def judge_all(results: list[Result], engine, on_progress=None) -> None:
    """⚖️ One judge (picked with /aijudge) reads every line that passed the checks, from every model: fair."""
    from .judge import judge
    todo = [t for r in results for t in r.lines if t.why is None]
    for i, t in enumerate(todo, 1):
        t.why = await judge(engine, t.text, PERSONA, t.key, t.lang)
        if on_progress is not None:
            await on_progress(i, len(todo))


def progress_text(phase: str, done: int, total: int, elapsed: float) -> str:
    """📶 '🧪 Writing: 5 of 24 lines / ⏱️ about 7 min left', worked out from the lines so far."""
    head = (f"🧪 Writing: {done} of {total} lines" if phase == "write"
            else f"⚖️ Judging: {done} of {total} lines")
    if done == 0:
        return f"{head}\n⏱️ working out the time…"
    left = max(1, math.ceil(elapsed / done * (total - done) / 60))
    tail = ", then ⚖️ the judge" if phase == "write" else ""
    return f"{head}\n⏱️ about {left} min left{tail}"


def report(r: Result, index: int) -> tuple[str, list]:
    """One model's results, numbered, with a ⭐ button for each line that could join her saved ones."""
    if r.error and not r.lines:
        return f"🧪 {short_model(r.model)}\n⚠️ {r.error}", []
    kept = sum(1 for t in r.lines if t.why is None)
    out = [f"🧪 {short_model(r.model)}", f"{kept}/{len(r.lines)} kept · {r.seconds:.1f} s each"]
    if r.error:
        out.append(f"⚠️ {r.error}")
    out.append("")
    stars = []
    for i, t in enumerate(r.lines):
        line = f"{i + 1}. {FLAGS.get(t.lang, t.lang)} {'✅' if t.why is None else '❌'} {t.text or '(nothing)'}"
        if t.why:
            line += f"\n     {t.why}"
        out.append(line)
        if usable(t):
            stars.append((f"⭐ {i + 1}", f"ait:{index}:{i}"))
    rows = [stars[i:i + 5] for i in range(0, len(stars), 5)]
    return "\n".join(out), rows


async def save_results(db, results: list[Result]) -> None:
    await db.kv_set(RESULTS_KV, json.dumps([asdict(r) for r in results]))


async def _keepers(db) -> list[list[str]]:
    try:
        return json.loads(await db.kv_get(KEEPERS_KV) or "[]")
    except ValueError:
        return []


def _apply(entries: list[list[str]]) -> None:
    M.keepers.clear()
    for lang, key, text in entries:
        M.keepers.setdefault((PERSONA, lang, key), [])
        M.keepers[(PERSONA, lang, key)].append(text)


async def load_keepers(db) -> None:
    """At startup: the lines the boss ⭐ kept."""
    _apply(await _keepers(db))


async def star(db, model_index: int, line_index: int) -> bool | None:
    """⭐: True = kept, False = taken back out, None = that line can't be used."""
    try:
        r = json.loads(await db.kv_get(RESULTS_KV) or "[]")[model_index]
        t = Tried(**r["lines"][line_index])
    except (ValueError, IndexError, KeyError, TypeError):
        return None
    if not usable(t):
        return None
    entries = await _keepers(db)
    entry = [t.lang, t.key, t.text]
    added = entry not in entries
    entries = entries + [entry] if added else [e for e in entries if e != entry]
    await db.kv_set(KEEPERS_KV, json.dumps(entries))
    _apply(entries)
    return added


# ---- 🏆 every model ever tested, even after it's deleted from the Pi -------------------------------------

HISTORY_KV, PICK_KV = "aitest_history_{lang}", "aitest_pick"   # 🌐 one scoreboard per language


async def history(db, lang: str | None = None) -> dict:
    try:
        return json.loads(await db.kv_get(HISTORY_KV.format(lang=lang or M.language)) or "{}")
    except ValueError:
        return {}


async def record(db, results: list[Result], day: str, lang: str | None = None) -> dict:
    """Add a round's scores to each model's totals (a model that stopped before writing isn't scored)."""
    lang = lang or M.language
    h = await history(db, lang)
    for r in results:
        if not r.lines:
            continue
        old = h.get(r.model, {"kept": 0, "total": 0, "seconds": 0.0, "runs": 0})
        total = old["total"] + len(r.lines)
        h[r.model] = {"kept": old["kept"] + sum(1 for t in r.lines if t.why is None), "total": total,
                      "seconds": round((old["seconds"] * old["total"] + r.seconds * len(r.lines)) / total, 1),
                      "runs": old["runs"] + 1, "day": day}
    await db.kv_set(HISTORY_KV.format(lang=lang), json.dumps(h))
    return h


def _rate(score: dict) -> int:
    return round(100 * score["kept"] / max(1, score["total"]))


def scoreboard(h: dict, on_pi: set, active: str | None = None, lang: str | None = None) -> str:
    """🏆 Best first: % of lines that passed every check, and seconds per line. ✅ in use · 💾 on the Pi · 🗑 gone."""
    if not h:
        return "🏆 No scores yet: /aitest to start."
    ranked = sorted(h.items(), key=lambda kv: (-_rate(kv[1]), kv[1]["seconds"]))
    out = [f"🏆 Every model tested ({LANG_NAMES.get(lang or M.language, lang or M.language)})"]
    for i, (model, s) in enumerate(ranked):
        mark = "✅" if model == active else "💾" if model in on_pi else "🗑"
        rounds = f" · {s['runs']} rounds" if s["runs"] > 1 else ""
        out.append(f"{i + 1}. {mark} {short_model(model)} · {_rate(s)}% kept · {s['seconds']:.0f} s{rounds}")
    out += ["", "✅ in use · 💾 on the Pi · 🗑 deleted (score kept)", "Kept % counts the checks, and the judge "
            "if one is on (/aijudge). ⭐ any line you like anyway."]
    return "\n".join(out)


def _default(models: list[str], h: dict) -> set[str]:
    new = {m for m in models if m not in h}
    return new or set(models)


async def chosen(db, models: list[str], h: dict) -> set[str]:
    try:
        saved = json.loads(await db.kv_get(PICK_KV) or "null")
    except ValueError:
        saved = None
    if saved is None:
        return _default(models, h)
    return {m for m in saved if m in models}


async def toggle(db, models: list[str], h: dict, index: int) -> set[str]:
    pick = await chosen(db, models, h)
    if 0 <= index < len(models):
        pick ^= {models[index]}
    await db.kv_set(PICK_KV, json.dumps(sorted(pick)))
    return pick


async def forget_pick(db) -> None:
    await db.kv_set(PICK_KV, None)


LANG_KV = "aitest_lang"
FLAGS = {"en": "🇺🇸", "es": "🇪🇸"}


async def test_lang(db) -> str:
    """🌐 The language /aitest writes in: the boss's pick, else Pochi's own language."""
    saved = await db.kv_get(LANG_KV)
    return saved if saved in LANG_NAMES else M.language


async def set_test_lang(db, lang: str) -> None:
    if lang in LANG_NAMES:
        await db.kv_set(LANG_KV, lang)


def picker(models: list[str], h: dict, chosen: set[str] | None, lang: str | None = None) -> tuple[str, list]:
    """/aitest: tick the models to test (the ones never tested come ticked), and pick the language."""
    lang = lang or M.language
    pick = _default(models, h) if chosen is None else chosen
    rows = []
    for i, m in enumerate(models):
        score = f"{_rate(h[m])}%" if m in h else "new"
        rows.append([(f"{'☑' if m in pick else '☐'} {short_model(m)[:24]} · {score}", f"aip:t:{i}")])
    rows.append([(f"{FLAGS[code]} {name}{' ✓' if code == lang else ''}", f"aip:l:{code}")
                 for code, name in LANG_NAMES.items()])
    rows.append([(f"▶️ Test {len(pick)}", "aip:go"), ("🏆 Scores", "aip:board")])
    text = ("🧪 Which models should write the test lines?\n"
            f"{len(KEYS)} lines each, in {LANG_NAMES.get(lang, lang)}. Scores are "
            "kept even after a model is deleted, so you can make room and try new ones.")
    return text, rows
