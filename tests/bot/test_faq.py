"""Pochi answers questions about herself from written answers: always right, always in character, no AI."""
import re

import pytest

from pochi.bot import faq

SMALL = faq.Sizes(send="50 MB", edit="20 MB")
BIG = faq.Sizes(send="1.8 GB", edit="1.8 GB")

# a real question for every topic, in English and Spanish
SAMPLES = {
    "blur": ["How do I blur content?", "cómo difumino un video?"],
    "milestones": ["What are the milestones?", "que son los hitos"],
    "big": ["can you send big videos?", "cual es el tamaño maximo"],
    "trim": ["how do i cut a video", "como recorto un video?"],
    "convert": ["how do I convert a video to mp4", "como convierto un video"],
    "audio": ["can i get just the mp3?", "quiero solo el audio"],
    "live": ["can you record a live stream?", "puedes grabar un directo?"],
    "share": ["how does the share button work?", "como comparto al canal"],
    "whatsapp": ["the video won't play on whatsapp", "como lo mando por whatsapp"],
    "inline": ["can I use you in other chats?", "puedo usarte en un grupo?"],
    "settings": ["where are the settings?", "donde estan los ajustes"],
    "concierge": ["what is the concierge?", "como cambio la personalidad"],
    "delete_link": ["can you delete my link after?", "puedes borrar mi link"],
    "tiktok_music": ["tiktok slideshow has no music", "el carrusel de tiktok no tiene musica"],
    "sites": ["what sites do you support?", "que paginas funcionan"],
    "instagram": ["is there an instagram limit?", "cuantos instagram puedo bajar al dia"],
    "photos": ["can you download photos?", "puedes bajar fotos de un album"],
    "stats": ["how do I see my stats?", "cuantos videos he bajado"],
    "queue": ["why is it taking so long?", "por que tarda tanto"],
    "failed": ["the download failed", "no funciono el link"],
    "privacy": ["do you save my links?", "guardas mis datos?"],
    "vanish": ["why do messages disappear?", "por que se borran los mensajes"],
    "about": ["what can you do?", "quien eres?"],
    "torrents": ["can you download torrents?", "como mando un magnet"],
    "subtitles": ["can you add subtitles?", "como le pongo subtitulos"],
}


def topic_of(text):
    hit = faq.match(text)
    return hit.name if hit else None


@pytest.mark.parametrize("name,text", [(n, t) for n, ts in SAMPLES.items() for t in ts])
def test_every_topic_is_found_in_english_and_spanish(name, text):
    assert topic_of(text) == name


def test_every_topic_has_a_sample_question():
    assert {t.name for t in faq.TOPICS} == set(SAMPLES)


def test_blur_points_to_the_real_switch():
    a = faq.answer("How do I blur content?", "pochi", SMALL)
    assert "/settings" in a and "Spoiler blur" in a and "🕵️‍♀️" in a


def test_milestones_are_the_real_numbers():
    a = faq.answer("What are the milestones?", "pochi", SMALL)
    assert "10" in a and "50" in a and "100" in a and "20, 30" not in a


def test_sizes_follow_big_files():
    assert "50 MB" in faq.answer("can you send big videos?", "pochi", SMALL)
    a = faq.answer("can you send big videos?", "pochi", BIG)
    assert "1.8 GB" in a and "50 MB" not in a
    assert "20 MB" in faq.answer("how do i cut a video", "normal", SMALL)
    assert "1.8 GB" in faq.answer("how do i cut a video", "normal", BIG)


def test_unrelated_questions_and_greetings_get_no_answer():
    for text in ("what's the capital of france?", "hi", "hola", "lol", "😂", ""):
        assert faq.answer(text, "pochi", SMALL) is None


def test_looks_like_a_question():
    assert faq.is_question("what's the capital of france?")
    assert faq.is_question("como se hace esto")
    assert not faq.is_question("hi")
    assert not faq.is_question("lol")


@pytest.mark.parametrize("persona", ["pochi", "normal"])
def test_every_answer_is_written_for_both_voices_and_fits(persona):
    for t in faq.TOPICS:
        for sizes in (SMALL, BIG):
            a = t.answer(persona, sizes)
            assert 20 < len(a) <= 400, (t.name, a)
            assert "{" not in a, (t.name, a)


def test_the_concierge_stays_calm():
    for t in faq.TOPICS:
        a = t.answer("normal", SMALL)
        assert "!" not in a and "~" not in a, (t.name, a)


def test_pochi_stays_pochi():
    for t in faq.TOPICS:
        a = t.answer("pochi", SMALL)
        assert not re.search(r"\b(pa'|ugh|whatever)\b", a, re.I), (t.name, a)
        assert ">_<" not in a


def test_no_private_names_in_answers():
    for t in faq.TOPICS:
        for p in ("pochi", "normal"):
            assert "mangoshop" not in t.answer(p, SMALL).lower()
