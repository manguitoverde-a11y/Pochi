"""⚖️ The judge: her checks can tell whether a line is well formed, not whether it makes sense. So a line that
passes them is read once more by a model, which answers three yes/no questions:

1. does it mean what the message should mean?
2. does it make sense?
3. does it sound like her (sweet and flirty, not creepy or rude; tú in Spanish)?

Only three yeses keep it. A judge that doesn't answer keeps nothing."""
from __future__ import annotations

import json
import logging
import re

log = logging.getLogger(__name__)
QUESTIONS = ("judge: doesn't mean that", "judge: doesn't make sense", "judge: not her voice")
VOICE = {
    ("pochi", "en"): "a sweet, flirty friend talking to the person (not creepy, not rude)",
    ("pochi", "es"): "una amiga dulce y coqueta que le habla de tú a la persona (no de usted, nada raro ni grosero)",
    ("normal", "en"): "a calm, polite hotel concierge",
    ("normal", "es"): "un conserje de hotel tranquilo y cortés que habla de usted",
}


SHAPE = {"type": "object",   # Ollama forces the answer into this shape, whatever the model
         "properties": {"means": {"type": "boolean"}, "makes_sense": {"type": "boolean"},
                        "her_voice": {"type": "boolean"}},
         "required": ["means", "makes_sense", "her_voice"]}


def _unclear(answer: str) -> str:
    said = re.sub(r"\s+", " ", (answer or "").strip().lower())[:40]
    return f"judge: unclear answer ({said})" if said else "judge: unclear answer"


def verdict(answer: str) -> str | None:
    """None for three yeses, else the first question that got a no (or 'unclear answer', with what it said)."""
    try:
        data = json.loads(answer)
        if isinstance(data, dict) and all(isinstance(data.get(k), bool) for k in SHAPE["required"]):
            for why, k in zip(QUESTIONS, SHAPE["required"]):
                if not data[k]:
                    return why
            return None
    except (ValueError, TypeError):
        pass
    said = re.findall(r"\b(yes|no|s[ií])\b", (answer or "").lower())[:3]
    if len(said) < 3:
        return _unclear(answer)
    for why, word in zip(QUESTIONS, said):
        if word == "no":
            return why
    return None


def _ask(line: str, plain: str, persona: str, lang: str) -> tuple[str, str]:
    voice = VOICE.get((persona, lang), VOICE[("pochi", "en")])
    if lang == "es":
        system = ("Revisas mensajes cortos de Pochi, un bot de Telegram. Respondes solo con tres palabras, "
                  "cada una sí o no.")
        prompt = (f"El mensaje debería significar: {plain}\nEl mensaje: {line}\n\n"
                  "1. ¿Significa eso? 2. ¿Tiene sentido? "
                  f"3. ¿Suena como {voice}?\nResponde solo con tres palabras, por ejemplo: sí sí no")
    else:
        system = "You check short messages from Pochi, a Telegram bot. You answer with three words, each yes or no."
        prompt = (f"The message should mean: {plain}\nThe message: {line}\n\n"
                  "1. Does it mean that? 2. Does it make sense? "
                  f"3. Does it sound like {voice}?\nReply with three words only, like: yes yes no")
    return system, prompt


async def judge(engine, line: str, persona: str, key: str, lang: str) -> str | None:
    """None if the model says yes three times, else why not."""
    from .writer import _pool
    system, prompt = _ask(line, _pool("normal", key, lang)[0], persona, lang)
    try:
        try:
            answer = await engine.generate(prompt, system=system, max_tokens=40, temperature=0, timeout=120,
                                           fmt=SHAPE)
        except TypeError:   # an engine without fixed-shape answers: three words it is
            answer = await engine.generate(prompt, system=system, max_tokens=10, temperature=0, timeout=120)
    except Exception as e:
        log.info("AI judge: no answer (%s)", type(e).__name__)
        return "judge: no answer"
    return verdict(answer)
