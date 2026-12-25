"""🇪🇸 The boss's rules for Pochi's Spanish, in one place: her saved lines are tested against them, and every
Spanish line her AI writes has to pass them too. Neutral Latin American Spanish, tú (the Concierge: usted),
no regional slang, nothing gendered at the user, no English pet names."""
from __future__ import annotations

import re

REGIONAL = r"\b(neta|chido|g[üu]ey|mae|pura vida|diay|pana|chamo|boludo|pa')(?!\w)"
VOSEO_STRICT = (r"\b(vos|sos|querés|tenés|podés|sabés|hacés|decís|sentís|venís|mirá|vení|decime|contame|"
                r"fijate|tomá|andá|esperá|probá|mandá|hablás|pensás|mandás)(?!\w)")   # tú, not vos
MORE_REGIONAL = r"\b(tantito|de plano|porras|manita de gato|qué onda|apachurr\w*|al toque)\b|\bde una(?=$|[\n,.!?])"
GENDERED_AT_USER = (r"\b(est[áa]s|est[ée]s|eres|seas|quedaste|quedes|qu[ée]date|te quedas|te ves|te veas|te sientes|"
                    r"te sientas)\s+(?:muy\s+|tan\s+|bien\s+)?((?!demasiad)\w{2,}(?:ad|id)[oa]s?|list[oa]s?|lind[oa]s?|bonit[oa]s?|"
                    r"guap[oa]s?|precios[oa]s?|nervios[oa]s?|tranquil[oa]s?|t[íi]mid[oa]s?|solit[oa]s?)\b")
MASCULINE_AT_USER = r"\b(tranquilito|desconocido|lo atiendo|atendiéndolo|atenderlo|listo ~|bienvenido|querid[oa]s?|guap[oa]s?)\b"
ENGLISH_PET_NAMES = r"\b(hun|bae|sweetie|cutiepie|babe)\b"
BROKEN = ("un graciecitas", "otro largo", "de tú y yo", "sacadora", "uno por uno")
OK_X = {"máx", "max", "amix", "x", "mix", "relax"}
_ENGLISH = set("the you your you're is are it it's and my to of for this that what with just so i'm i'll "
               "can't don't".split())
_SPANISH = set("el la los las tu tus te es un una de del que en y por para con lo ya me mi no se está "
               "aquí eso esto como pero".split())


def problem(line: str) -> str | None:
    """None if a Spanish line follows the rules, else why not (in a few words)."""
    low = line.lower()
    words = re.findall(r"[a-záéíóúñü@']+", re.sub(r"\{\w+\}|/\w+", "", low))
    if re.search(REGIONAL, low) or re.search(MORE_REGIONAL, low) or re.search(VOSEO_STRICT, low):
        return "regional slang"
    if [w for w in words if "@" in w.strip("@")] or [w for w in words if w.endswith(("x", "xs")) and w not in OK_X]:
        return "x or @ endings"
    if re.search(GENDERED_AT_USER, low) or re.search(MASCULINE_AT_USER, low) or re.search(r"\b\w+[oa]s?/[oa]s?\b", low):
        return "gendered at the user"
    if re.search(ENGLISH_PET_NAMES, low):
        return "english pet name"
    if any(b in low for b in BROKEN):
        return "broken spanish"
    if low.count("¡") > low.count("!") or low.count("¿") > low.count("?"):
        return "unclosed ¡ or ¿"
    return None


def looks_english(line: str) -> bool:
    """More English little words than Spanish ones: the model forgot which language it was writing."""
    words = re.findall(r"[a-záéíóúñü']+", line.lower())
    return sum(w in _ENGLISH for w in words) > sum(w in _SPANISH for w in words)
