"""PROTOLAB 0.7.7: two ways a simulation's runs could agree on a wrong figure. A field
today's code reads was proposed as new, so today's program ran without it; and a row
from before the change stood in for the case after it."""

from typing import Any

import pytest

from core.agents.protolab import mapping
from core.agents.protolab.accept import frame_problems
from core.agents.protolab.constants_check import identifiers
from core.agents.protolab.inputs import Piece
from core.agents.protolab.schemas import Frame
from core.agents.protolab.structure_check import read_today_problems
from core.agents.protolab.tests.db_world import TABLES, query_dict, ref, rows
from core.agents.protolab.tests.world import INPUTS, frame, frame_dict

CAP = "acme/comp:comp/quota.py#cap"
PIECE = Piece(
    ref=CAP,
    path="comp/quota.py",
    start_line=1,
    lines=(
        "def cap(payout, attainment_bp):",
        '    """Capped by region at full attainment."""',
        "    # tier is not read here",
        "    if attainment_bp > 10000:",
        "        return payout * 10000 // attainment_bp",
        '    return payout + row["bonus_cents"] + log("the manager said no")',
    ),
)
PIECES = {CAP: PIECE}


def proposing(name: str, column: str | None = None, **changes: Any) -> Frame:
    column = column or name
    fields = [
        *frame_dict()["record_schema"]["fields"],
        {"name": name, "type": "int", "proposed": f"deal.{column}"},
    ]
    new = {"table": "deal", "name": column, "type": "integer", "why": "Attainment"}
    return frame(
        record_schema={"entity": "deal", "fields": fields},
        proposed={"database": {"columns": [new]}},
        **({"cites": [CAP]} | changes),
    )


def test_a_field_todays_code_reads_isnt_new() -> None:
    [problem] = read_today_problems(proposing("attainment_bp"), PIECES)
    assert problem.startswith(f"field attainment_bp is proposed, but {CAP} already")
    renamed = proposing("attainment", "attainment_bp")  # by its column's name too
    assert len(read_today_problems(renamed, PIECES)) == 1
    assert len(read_today_problems(proposing("bonus_cents"), PIECES)) == 1  # a key


def test_a_new_field_stays_proposable() -> None:
    for name in ("region", "tier", "manager", "attainment"):  # prose, or part of a name
        assert read_today_problems(proposing(name), PIECES) == []
    uncited = proposing("attainment_bp", cites=[])
    assert read_today_problems(uncited, PIECES) == []
    plan = Piece(CAP, "P / cap", 1, ("attainment_bp * 2",), module="P", name="cap")
    assert read_today_problems(proposing("attainment_bp"), {CAP: plan}) == []


def test_the_frames_checks_hold_it() -> None:
    given = proposing("amount_cents_new", "deal", cites=frame_dict()["cites"])
    assert any("already reads it" in p for p in frame_problems(given, INPUTS))


def test_identifiers_leave_comments_and_prose_out() -> None:
    found = identifiers(PIECE)
    assert {"cap", "payout", "attainment_bp", "row", "bonus_cents"} <= found
    assert not found & {"region", "tier", "manager"}


def dated(kind: str = "normal", posted: str = "2027-02-01") -> Frame:
    """The world's frame with a start date and one case on or around it."""
    base = frame_dict(record_query=query_dict(filters={}))
    base["record_schema"]["fields"].append({"name": "posted", "type": "date"})
    base["record_query"]["table_map"]["posted"] = ref("posted")
    for r in base["records"]:
        r["posted"] = posted
    start = {"name": "starts", "value": "2027-01-01", "source": {"request": "x"}}
    base["params"].append(start)
    base["scenarios"][0]["kind"] = kind
    return Frame.model_validate(base)


def read(frame: Frame, *days: str) -> str | None:
    """The date of the row S1 runs on; None when it keeps its own record."""
    got = rows(
        *(["10.00", "5.00", d] for d in days),
        columns=("net_total", "credits", "posted"),
    )
    when = got.columns[2].model_copy(update={"type": "date"})
    column = TABLES["s.invoice"]
    fixed = [
        c if c.name != "posted" else c.model_copy(update={"type": "date"})
        for c in column.columns
    ]
    tables = TABLES | {"s.invoice": column.model_copy(update={"columns": fixed})}
    got = got.model_copy(update={"columns": [*got.columns[:2], when]})
    record = mapping.to_record(frame, "S1", got, {}, tables)
    return str(record["posted"]) if record else None


@pytest.mark.parametrize(
    ("own", "days", "runs_on"),
    [
        ("2027-02-01", ("2026-12-26",), None),  # before the change: not the case after
        ("2027-02-01", ("2027-01-01",), None),  # nor the day it starts
        ("2027-02-01", ("2026-12-26", "2027-03-05"), "2027-03-05"),
        ("2026-12-01", ("2027-03-05", "2026-12-26"), "2026-12-26"),
    ],
)
def test_a_row_runs_only_on_its_cases_side_of_the_change(
    own: str, days: tuple[str, ...], runs_on: str | None
) -> None:
    assert read(dated(posted=own), *days) == runs_on


def test_a_boundarys_row_sits_on_the_param() -> None:
    boundary = dated("boundary", "2027-01-01")
    assert read(boundary, "2026-12-31", "2027-01-01") == "2027-01-01"
    assert read(boundary, "2026-12-31") is None
    later = dated("boundary")  # the right side, but on no param's value
    assert read(later, "2027-02-01") is None
