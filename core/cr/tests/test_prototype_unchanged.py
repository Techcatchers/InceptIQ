"""A function that stays as it is, once PROTOLAB is sent it (0.7.9): the simulation
stores it only when its figures rest on it, and it overlaps no signed contract."""

from collections.abc import Mapping, Sequence
from dataclasses import replace
from types import SimpleNamespace
from typing import Any, cast

import pytest

from core.agents.protolab.pieces import Piece
from core.agents.protolab.tests.world import INPUTS, REF, frame, logic
from core.cr import coverage
from core.cr.prototype.inputs import Read
from core.cr.prototype.matrix import (
    _used as used,  # pyright: ignore[reportPrivateUsage]
)
from core.cr.prototype.store import (
    _sources as overlapped,  # pyright: ignore[reportPrivateUsage]
)

pytestmark = pytest.mark.anyio
USED, UNUSED = "acme/comp:credits.py#net", "acme/comp:labels.py#title"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def _stays(ref: str) -> Piece:
    return Piece(ref, "x.py", 1, ("def f(): ...",), unchanged=True)


def test_an_unchanged_function_is_stored_only_when_something_cites_it() -> None:
    """Act 6 reads a stored slice's edit as a change to the logic, so one that nothing
    used mustn't be stored; one that may change always is."""
    changes = next(p for s in INPUTS.systems for p in s.pieces if p.ref == REF)
    uncited = replace(changes, ref="acme/comp:rates.py#other")
    sent = [changes, uncited, _stays(USED), _stays(UNUSED)]

    def kept(cites: list[str]) -> list[str]:
        framed = frame(cites=cites)
        return [p.ref for p in used(sent, framed, [logic()])]

    assert kept([REF]) == [REF, uncited.ref]
    assert kept([REF, USED]) == [REF, uncited.ref, USED]


async def test_an_unchanged_function_overlaps_no_signed_contract(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[Mapping[str, Sequence[str]]] = []

    def none(_: object, touched: Mapping[str, Sequence[str]], __: object) -> list[Any]:
        seen.append(touched)
        return []

    monkeypatch.setattr(coverage, "baselines", none)
    system = INPUTS.systems[0]
    pieces = (*system.pieces, _stays(USED))
    read = Read(replace(INPUTS, systems=(replace(system, pieces=pieces),)), [])
    bundle = cast("Any", SimpleNamespace(cr=None, closed=[]))
    assert await overlapped(bundle, read) == ()
    assert seen == [{system.ref.id: [p.ref for p in system.pieces]}]
