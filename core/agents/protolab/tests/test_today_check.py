"""Check 12 (0.7.8): two programs that leave the same rule out of today agree on a wrong
figure, so code compares each with what today's code reads."""

import textwrap
from dataclasses import replace

import pytest

from core.agents.protolab import accept, today_check
from core.agents.protolab.inputs import Piece, SystemIn
from core.agents.protolab.schemas import Frame, Logic, SystemRef
from core.agents.protolab.tests.world import INPUTS, frame, frame_dict, logic

CAP, RATE = "acme/comp:comp/quota.py#cap", "acme/comp:comp/rates.py#rate"
PIECES = {
    CAP: Piece(
        CAP,
        "comp/quota.py",
        1,
        (
            "def cap(payout_cents, attainment_bp):",
            "    if attainment_bp > 10000:",
            "        return payout_cents * 10000 // attainment_bp",
            "    return payout_cents",
        ),
    ),
    RATE: Piece(
        RATE,
        "comp/rates.py",
        1,
        (
            "def rate(deal):",
            "    # the region is not read here",
            "    if not deal.closed:",
            "        return 0",
        ),
    ),
}
FIELDS: list[dict[str, object]] = [
    {"name": "payout_cents", "type": "int", "unit": "USD cents"},
    {"name": "attainment_bp", "type": "int"},
    {"name": "closed", "type": "bool"},
    {"name": "region", "type": "str"},
]
FULL_BP = {
    "name": "full_bp",
    "value": 10000,
    "source": {"cite": CAP, "lines": [2]},
}
WHOLE = """def run(record, params):
    pay = record["payout_cents"]
    if not record.get("closed"):
        pay = 0
    elif record["attainment_bp"] > params["full_bp"]:
        pay = pay * params["full_bp"] // record["attainment_bp"]
    return {"outputs": {"pay_cents": pay}, "trace": []}
"""
UNCAPPED = """def run(record, params):
    pay = record["payout_cents"] if record["closed"] else 0
    params["full_bp"]
    return {"outputs": {"pay_cents": pay}, "trace": [{"uses": ["attainment_bp"]}]}
"""


def framed(*fields: dict[str, object], cites: tuple[str, ...] = (CAP, RATE)) -> Frame:
    return frame(
        record_schema={"entity": "deal", "fields": list(fields or FIELDS)},
        params=[*frame_dict()["params"], FULL_BP],
        cites=list(cites),
    )


def today(code: str, *cites: str) -> Logic:
    base = logic().model_dump(mode="json")
    base["as_is"] = {"code": code, "cites": [{"ref": c, "lines": [1]} for c in cites]}
    return Logic.model_validate(base)


def test_a_today_that_uses_all_the_code_reads_has_no_gap() -> None:
    assert today_check.gaps(today(WHOLE), framed(), PIECES) == {}


def test_a_rule_left_out_of_today_is_named_with_its_code() -> None:
    """SIM-0012: no cap, so both programs paid the uncapped amount and agreed. A bare
    read and a trace step's ``uses`` aren't uses."""
    assert today_check.gaps(today(UNCAPPED), framed(), PIECES) == {
        "attainment_bp": CAP,
        "full_bp": CAP,
    }


def test_a_condition_the_program_skips_is_named() -> None:
    """SIM-0014: a deal that isn't closed was paid."""
    skipped = WHOLE.replace('if not record.get("closed")', "if False")
    assert today_check.gaps(today(skipped), framed(), PIECES) == {"closed": RATE}


def test_a_value_only_the_trace_shows_isnt_used() -> None:
    """SIM-0015: the retry read the field for a trace step and computed nothing with it.
    A step's own dict and a helper that builds one both count as the trace."""
    step = (
        '{"step": 1, "label": "Closed", "node": "closed", "value": closed, "uses": []}'
    )
    for shown in (
        f"    trace.append({step})\n",
        f"    def note(closed):\n        trace.append({step})\n    note(closed)\n",
    ):
        code = (
            'def run(record, params):\n    trace = []\n    closed = record["closed"]\n'
            + shown
            + WHOLE.partition("\n")[2].replace('not record.get("closed")', "TEST")
        )
        skipped = today(code.replace("TEST", "False"))
        assert today_check.gaps(skipped, framed(), PIECES) == {"closed": RATE}
        used = today(code.replace("TEST", "not closed"))
        assert today_check.gaps(used, framed(), PIECES) == {}


HELPED = """def run(record, params):
    trace = []
    def capped(pay, bp, full):
{body}
    pay = record["payout_cents"] if record["closed"] else 0
    pay = capped(pay, record["attainment_bp"], params["full_bp"])
    return {{"outputs": {{"pay_cents": pay}}, "trace": trace}}
"""
STEP = 'trace.append({"step": 1, "node": "cap", "value": bp, "uses": []})'


@pytest.mark.parametrize(
    "body",
    [
        f"{STEP}\nreturn pay * full // bp if bp > full else pay",
        f"{STEP}\nif bp > full:\n    return 0\nreturn 1",
        f"out = pay * full // bp\n{STEP}\nreturn out",
    ],
)
def test_a_helper_that_computes_and_traces_is_the_programs_own(body: str) -> None:
    code = HELPED.format(body=textwrap.indent(body, " " * 8))
    assert today_check.gaps(today(code), framed(), PIECES) == {}


@pytest.mark.parametrize(
    ("line", "owed"),
    [
        ("    policy = POLICIES.for_date(deal.region)", False),
        ("    policy = POLICIES.for_date(when=deal['region'])", False),
        ("    policy = capped(deal.region)", True),  # the cited code defines it
        ("    policy = max(deal.region, 0)", True),  # Python's own: it computes
        ("    policy = POLICIES.for_date(deal.region + 1)", True),
        ("    policy = POLICIES.for_date(deal.region) if deal.region else 0", True),
    ],
)
def test_a_value_only_handed_to_a_lookup_isnt_owed(line: str, owed: bool) -> None:
    """SIM-0018: the code only looks its policy up by the posting date, in code the
    program wasn't sent, and the record carries the rate that gives."""
    rate = PIECES[RATE]
    lines = (*rate.lines, line, "    return policy", "def capped(x):", "    return x")
    pieces = PIECES | {RATE: replace(rate, lines=lines)}
    gaps = today_check.gaps(today(WHOLE), framed(), pieces)
    assert gaps == ({"region": RATE} if owed else {})


def test_a_constant_the_code_no_longer_has_isnt_asked_for() -> None:
    """Act 6 reads a system again after its fix, with the contract's frame: the old
    figure is gone from the code, so today's program can't use it."""
    uncapped = {CAP: replace(PIECES[CAP], lines=("def cap(pay):", "    return pay"))}
    fixed = PIECES | uncapped
    assert today_check.gaps(today(UNCAPPED), framed(), fixed) == {}


def test_only_the_systems_own_cited_code_counts() -> None:
    skipped = WHOLE.replace('if not record.get("closed")', "if False")
    quota_only = framed(cites=(CAP,))
    assert today_check.gaps(today(skipped), quota_only, PIECES) == {}
    assert today_check.gaps(today(skipped, RATE), quota_only, PIECES) == {
        "closed": RATE  # the program cites it itself
    }
    assert today_check.gaps(today(UNCAPPED), framed(), {}) == {}  # another system's
    proposed = [
        f | ({"proposed": "deal.closed"} if f["name"] == "closed" else {})
        for f in FIELDS
    ]
    assert today_check.gaps(today(skipped), framed(*proposed), PIECES) == {}


def clean(_code: str, _entry: str) -> list[str]:
    """A lint that finds nothing."""
    return []


def test_the_logic_is_asked_once_and_stands_on_its_last_reply() -> None:
    system = SystemIn(
        SystemRef(id="code:acme/comp", label="acme/comp", kind="code", commit="a" * 40),
        tuple(PIECES.values()),
    )
    given = today(UNCAPPED, CAP)

    def asked(*, last: bool) -> list[str]:
        found = accept.logic_problems(given, system, framed(), INPUTS, clean, last=last)
        return [p for p in found if p.startswith("as_is never uses")]

    first = asked(last=False)
    assert [p.split(",")[0] for p in first] == [
        "as_is never uses attainment_bp",
        "as_is never uses full_bp",
    ]
    assert asked(last=True) == []
    assert today_check.TODAY_GAP in accept.WAIVED
