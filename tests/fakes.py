"""Shared test doubles."""
from __future__ import annotations

from typing import Callable

from vid_down.engines.runner import RunResult


class FakeRunner:
    """Responds from (predicate, response) rules; response may be RunResult, Exception or callable(argv)."""

    def __init__(self, rules=None):
        self.rules = list(rules or [])
        self.calls: list[list[str]] = []

    def add(self, predicate: Callable[[list[str]], bool], response):
        self.rules.append((predicate, response))
        return self

    async def run(self, argv, *, timeout, stage, cwd=None, on_output=None):
        self.calls.append(list(argv))
        for i, (pred, resp) in enumerate(self.rules):
            if pred(argv):
                if isinstance(resp, list):  # sequence of responses, consumed in order
                    r = resp.pop(0) if len(resp) > 1 else resp[0]
                else:
                    r = resp
                if isinstance(r, Exception):
                    raise r
                if callable(r):
                    r = r(argv)
                return r
        return RunResult(0, "", "")


def tool(name):
    return lambda argv: argv[0] == name
