"""✍️ Spelling for AI lines: every word must be English, one of Pochi's own saved words, or her slang.

The word list comes from SCOWL (via hunspell en_US), lowercase words only, so acronyms and names
("DAT", "LNG") don't sneak in. Its license is in WORDS-LICENSE next to it."""
from __future__ import annotations

import functools
import gzip
import re
from pathlib import Path

from ..text import messages as M

SLANG = set("bestie cutiepie hun cupcake sweetie fr ngl lowkey highkey sus delulu tbh idk istg iykyk bussin "
            "periodt rizz slay vibe vibes "
            "u ur rn pls plz thx ty tysm lil omg lemme gonna wanna gotta gotchu kinda sorta vid vids deets "
            "sowwy sowy bby bae pookie bestie hun babes cuties okie yay hehe np".split())
SITES = set("instagram tiktok youtube reddit twitch kick seedr telegram discord bluesky threads pixiv tumblr "
            "facebook opensubtitles".split())
CUTE = set("uwu owo kawaii arigatou arigato sugoi yatta senpai hehe teehee".split())   # the profile allows these
TEXTSPEAK = set("dat dis dem dey da dere wat".split())   # dictionary words, but not how she spells
_SUFFIXES = (("'s", ""), ("s", ""), ("es", ""), ("ies", "y"), ("ed", ""), ("ed", "e"), ("d", ""), ("ied", "y"),
             ("ing", ""), ("ing", "e"), ("ly", ""), ("er", ""), ("est", ""), ("'ll", ""), ("'re", ""), ("'ve", ""))
STYLE = {"y'all", "lil", "bout", "cause", "em", "til", "cuz", "gimme", "lemme", "ya", "tryna"}   # her apostrophe style
_WORD = re.compile(r"(?<![\w'])[a-z][a-z']*")


@functools.cache
def _english() -> frozenset:
    with gzip.open(Path(__file__).with_name("words.txt.gz"), "rt", encoding="utf-8") as f:
        return frozenset(f.read().split())


@functools.cache
def _saved() -> frozenset:
    words = set()
    for persona in M.PERSONAS.values():
        for key, value in vars(persona).items():
            if key.isupper():
                for line in value if isinstance(value, tuple) else (value,):
                    if isinstance(line, str):
                        words |= set(_WORD.findall(re.sub(r"\{\w+\}", "", line.lower())))
    return frozenset(w.strip("'") for w in words)


def _known(word: str) -> bool:
    if word in TEXTSPEAK:
        return False
    if word in _all():
        return True
    return any(word.endswith(suf) and ("'" in suf or len(word) - len(suf) + len(rep) >= 3) and word[:-len(suf)] + rep in _all()
               for suf, rep in _SUFFIXES)


@functools.cache
def _all() -> frozenset:
    return _english() | SLANG | SITES | CUTE | _saved()


def unknown(line: str) -> list[str]:
    """The words in a line that aren't spelled right (placeholders, commands and 50mb-style units are skipped)."""
    text = re.sub(r"\{\w+\}|/\w+|\d+[a-z]*", " ", line.lower())
    wrong = []
    for token in _WORD.findall(text):
        w = token.strip("'")
        if not w or w in STYLE or _known(w):
            continue
        if token.endswith("in'") and _known(w + "g"):   # comin', nothin': her dropped g
            continue
        wrong.append(w)
    return wrong
