"""Check 12 (PROTOLAB 0.7.8): today's program uses what today's code uses. Pure.

Two runs share one frame, so a rule the frame or both programs leave out of today shows
no difference between them: they agree on a wrong figure (SIM-0012's missing cap), or
one skips a condition the code has (SIM-0014's unclosed deal). The code sent says which
values its rule reads, so code compares. Read by name: a field the frame names other
than the code does is missed, never refused.
"""

from collections.abc import Mapping

from core.agents.protolab.checks import key_reads
from core.agents.protolab.constants_check import identifiers
from core.agents.protolab.pieces import Piece
from core.agents.protolab.schemas import Frame, FromCite, Logic

TODAY_GAP = "today_gap"
"""The failure kind that names what a run's today still leaves out after its retry. The
run stands: the value may already be part of another field."""


def gaps(logic: Logic, frame: Frame, pieces: Mapping[str, Piece]) -> dict[str, str]:
    """Each record field the cited code reads, and each constant the frame cites from
    it, that ``as_is`` never uses, and the ref that has it. ``pieces`` are the logic's
    own system's; the code read is what the frame and ``as_is`` cite of them."""
    found: dict[str, str] = {}
    refs = dict.fromkeys([*frame.cites, *(c.ref for c in logic.as_is.cites)])
    read = {
        ref: identifiers(piece)
        for ref in refs
        if (piece := pieces.get(ref)) is not None and piece.module is None
    }
    for spec in frame.record_schema.fields:
        ref = next((r for r, names in read.items() if spec.name in names), None)
        if ref is not None and spec.proposed is None:
            found[spec.name] = ref
    for p in frame.params:
        if isinstance(p.source, FromCite) and p.source.cite in pieces:
            found[p.name] = p.source.cite
    used = key_reads(logic.as_is.code, set(found))
    return {name: ref for name, ref in found.items() if not used.get(name)}


def problems(logic: Logic, frame: Frame, pieces: Mapping[str, Piece]) -> list[str]:
    """The gaps for the logic's one retry; waived on its last reply (``TODAY_GAP``)."""
    return [
        f"as_is never uses {name}, which {ref} reads today: apply what those lines do"
        " with it, whatever the request changes, or a record it matters for shows a"
        " wrong today. If another field already holds its effect, leave it out and say"
        " so in a today line that cites them"
        for name, ref in gaps(logic, frame, pieces).items()
    ]
