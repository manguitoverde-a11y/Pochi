"""Run a handler in the personality the person picked in /settings (Pochi if unset or unreadable)."""
from __future__ import annotations

import logging

from ..text import messages as M

log = logging.getLogger(__name__)


async def in_persona(prefs, event, call):
    user = getattr(event, "from_user", None)
    persona = M.DEFAULT
    if user is not None and prefs is not None:
        try:
            persona = await prefs.persona(user.id)
        except Exception:
            log.exception("could not read the personality setting")
    with M.speaking(persona):
        return await call()
