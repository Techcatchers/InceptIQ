"""Check 5 drops claims, never a scenario. One whose every claim failed stays, its claims
emptied, whether its figures change (what moved) or not (what the change leaves alone,
such as a deal closed before the start date). With no claim holding and no figure
changing anywhere, the run proves nothing, so none is kept."""

from core.agents.protolab.schemas import Execution, Run, RunCell
from core.agents.protolab.tests.world import frame, frame_dict
from core.cr.prototype.matrix import dropped_claims, verified

SYSTEM = "code:acme/comp"


def _cell(scenario: str, today: int, after: int) -> RunCell:
    return RunCell(
        scenario=scenario,
        system=SYSTEM,
        as_is=Execution(outputs={"commission_cents": today}),
        to_be=Execution(outputs={"commission_cents": after}),
    )


def test_a_failed_claim_never_takes_its_scenario() -> None:
    scenarios = [s | {"exercises": ["D2"]} for s in frame_dict()["scenarios"]]
    f = frame(scenarios=scenarios)
    run = Run(
        model="workhorse",
        ok=True,
        code_hash="0" * 64,
        logic=[],
        cells=[
            _cell("S1", 1_800_000, 1_800_000),  # nothing changes: kept too
            _cell("S2", 600_000, 640_000),  # the change shows: kept, claim emptied
            _cell("S3", 1_350_000, 1_800_000),
        ],
    )
    kept, dropped = verified(f, [run], {})  # no alternative ran: every claim fails
    assert {s.id: s.exercises for s in kept} == {"S1": [], "S2": [], "S3": []}
    assert dropped == 3
    assert [d["scenario"] for d in dropped_claims(f, kept, [run], {})] == [
        "S1",
        "S2",
        "S3",
    ]  # every failed claim still reported


def test_a_run_that_changes_nothing_and_proves_nothing_keeps_no_scenario() -> None:
    scenarios = [s | {"exercises": ["D2"]} for s in frame_dict()["scenarios"]]
    same = [_cell(s, 600_000, 600_000) for s in ("S1", "S2", "S3")]
    run = Run(model="workhorse", ok=True, code_hash="0" * 64, logic=[], cells=same)
    assert verified(frame(scenarios=scenarios), [run], {}) == ([], 3)


def test_a_refused_cell_shows_no_change() -> None:
    scenarios = [s | {"exercises": ["D2"]} for s in frame_dict()["scenarios"]]
    refused = _cell("S2", 600_000, 640_000).model_copy(update={"refused": True})
    run = Run(
        model="workhorse", ok=False, code_hash="0" * 64, logic=[], cells=[refused]
    )
    assert verified(frame(scenarios=scenarios), [run], {}) == ([], 3)


def test_only_the_picked_run_shows_the_change() -> None:
    """Two runs: a change only the run the pick didn't choose shows proves nothing, as
    every scenario would read "unchanged" from the picked run."""
    scenarios = [s | {"exercises": ["D2"]} for s in frame_dict()["scenarios"]]
    f = frame(scenarios=scenarios)

    def run(after: int) -> Run:
        cells = [_cell("S2", 600_000, after)]
        return Run(
            model="workhorse", ok=True, code_hash="0" * 64, logic=[], cells=cells
        )

    picked, other = run(600_000), run(640_000)  # only the other run moves S2
    assert len(verified(f, [picked, other], {})[0]) == len(scenarios)
    assert verified(f, [picked, other], {}, only={SYSTEM: [0]})[0] == []
