"""✍️🇪🇸 Spanish spelling for AI lines, with hunspell (on the Pi: sudo apt install hunspell hunspell-es).
Her own saved Spanish words, her slang and site names always count as spelled right. Without hunspell or a
Spanish dictionary there's no speller, and Spanish lines skip this one check."""
from __future__ import annotations

import functools
import re
import shutil
import subprocess
from pathlib import Path
from typing import Callable, Iterable

DICTS = Path("/usr/share/hunspell")
PREFERRED = ("es_CR", "es_MX", "es_419", "es_ES")
_WORD = re.compile(r"[a-záéíóúñü]+(?:'[a-z]+)?")


def find_spanish(folder: Path = DICTS, which=shutil.which) -> str | None:
    """The Spanish dictionary hunspell should use, or None if hunspell or a Spanish dictionary is missing."""
    if not which("hunspell"):
        return None
    names = sorted(p.stem for p in Path(folder).glob("es*.dic")) if Path(folder).is_dir() else []
    for name in PREFERRED:
        if name in names:
            return name
    return names[0] if names else None


def _run(argv: list[str], text: str) -> str:
    return subprocess.run(argv, input=text, capture_output=True, text=True, timeout=10).stdout


def hunspell_speller(run: Callable[[list[str], str], str], dictionary: str,
                     known: Iterable[str] = ()) -> Callable[[str], list[str]]:
    known = {w.lower() for w in known}
    chat = re.compile(r"^(a+y+|a+w+|j+[aeiou]+(?:j+[aeiou]+)+|u+f+|u+y+|m+h*m+|o+h+|e+h+)$")   # ayy, jaja, jejeje, uff

    def unknown(line: str) -> list[str]:
        text = re.sub(r"\{\w+\}|/\w+|#|\d+[a-z]*", " ", line.lower())
        words = _WORD.findall(text)
        if not words:
            return []
        flagged = set(run(["hunspell", "-d", dictionary, "-l"], " ".join(words)).split())
        return [w for w in dict.fromkeys(words) if w in flagged and w not in known and not chat.match(w)]

    return unknown


PET_NAMES = {"lindura", "lindurita", "tesoro", "tesorito", "cielo", "cielito", "corazón", "corazoncito", "cariñito",
             "bestie", "patrón"}   # her pet names and their cute forms


@functools.cache
def _her_words() -> frozenset:
    from ..text import normal_es, pochi_es
    from .words import CUTE, SITES, SLANG
    words = set(SLANG | SITES | CUTE) | PET_NAMES
    for mod in (pochi_es, normal_es):
        for key, value in vars(mod).items():
            if key.isupper():
                for line in value if isinstance(value, tuple) else (value,):
                    if isinstance(line, str):
                        words |= set(_WORD.findall(re.sub(r"\{\w+\}", "", line.lower())))
    return frozenset(words)


def spanish_speller() -> Callable[[str], list[str]] | None:
    name = find_spanish()
    return hunspell_speller(_run, name, _her_words()) if name else None
