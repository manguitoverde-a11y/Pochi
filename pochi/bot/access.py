"""Allowlist and admin checks."""
from __future__ import annotations

from ..config import Settings


def is_allowed(user_id: int | None, settings: Settings) -> bool:
    return user_id is not None and (user_id in settings.allowed_user_ids or user_id == settings.admin_id)


def is_admin(user_id: int | None, settings: Settings) -> bool:
    return user_id is not None and user_id == settings.admin_id
