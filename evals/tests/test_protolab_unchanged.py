"""PROTOLAB 0.7.9's eval case offline: a function that stays as it is but that today's
result passes through (SIM-0019, whose customer credits came off in one). No model or
sandbox is called."""

from types import SimpleNamespace
from typing import Any

from core.agents.protolab import agent
from evals.protolab import cases


def test_the_unchanged_functions_are_sent_marked() -> None:
    set_id, (case,) = cases.load(cases.UNCHANGED)
    assert (set_id, case.id) == ("protolab_unchanged", "unchanged-billable-weight")
    (system,) = case.read.inputs.systems
    assert [p.unchanged for p in system.pieces] == [False, True, True]
    sent = agent.system_text(system)
    assert sent.count('unchanged="true"') == 2
    assert 'weight.py" commit="8c2e5d1f7a3b9064e1d8c5a2f0b7e6d4a9c3f1b8" unch' in sent


def test_the_labelled_figures_are_what_the_slices_compute() -> None:
    """The hand-labelled today against the slices themselves (ours, never a model's):
    without the packaging taken off first, PC-1 would be charged 3600."""
    _, (case,) = cases.load(cases.UNCHANGED)
    (system,) = case.read.inputs.systems
    code: dict[str, Any] = {}
    for piece in system.pieces:
        exec("\n".join(piece.lines), code)  # noqa: S102 - this set's own slices
    assert case.expect.as_is is not None
    for kept in case.read.kept:
        parcel = SimpleNamespace(**kept.values)
        paid = code["charge_cents"](parcel, code["billable_grams"](parcel))
        assert paid == case.expect.as_is["values"][kept.record_id]
