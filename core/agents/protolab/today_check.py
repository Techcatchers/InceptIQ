"""Check 12 (PROTOLAB 0.7.8): today's program uses what today's code uses. Pure.

Two runs share one frame, so a rule the frame or both programs leave out of today shows
no difference between them: they agree on a wrong figure (SIM-0012's missing cap), or
one skips a condition the code has (SIM-0014's unclosed deal). The code sent says which
values its rule reads, so code compares. Read by name: a field the frame names other
than the code does is missed, never refused.
"""

import ast
from collections.abc import Mapping

from core.agents.protolab.checks import key_reads
from core.agents.protolab.constants_check import identifiers
from core.agents.protolab.pieces import Piece
from core.agents.protolab.schemas import Frame, FromCite, Logic

TODAY_GAP = "today_gap"
"""The failure kind that names what a run's today still leaves out after its retry. The
run stands: the value may already be part of another field."""


_STEP = frozenset({"step", "node"})
"""The keys a trace step always has (check 4)."""


def _is_step(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Dict)
        and {k.value for k in node.keys if isinstance(k, ast.Constant)} >= _STEP
    )


class _NoTrace(ast.NodeTransformer):
    """The program without its trace: each step's dict, and each call of a helper that
    builds one, taken out, since a value only shown there changes no figure."""

    def __init__(self, helpers: set[str]) -> None:
        self.helpers = helpers

    def visit_Dict(self, node: ast.Dict) -> ast.AST:
        return ast.Constant(None) if _is_step(node) else self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> ast.AST:
        if isinstance(node.func, ast.Name) and node.func.id in self.helpers:
            return ast.Constant(None)
        return self.generic_visit(node)


def _computing(code: str) -> str:
    """``code`` as ``_NoTrace`` leaves it; as given when it doesn't parse (the lint's to
    refuse)."""
    try:
        tree = ast.parse(code)
    except SyntaxError, ValueError, RecursionError, MemoryError:
        return code
    helpers = {
        f.name
        for f in ast.walk(tree)
        if isinstance(f, ast.FunctionDef) and any(_is_step(n) for n in ast.walk(f))
    }
    return ast.unparse(_NoTrace(helpers).visit(tree))


def gaps(logic: Logic, frame: Frame, pieces: Mapping[str, Piece]) -> dict[str, str]:
    """Each record field the cited code reads, and each constant the frame cites from
    it, that ``as_is`` never computes with (one it only shows in the trace isn't used),
    and the ref that has it. ``pieces`` are the logic's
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
    used = key_reads(_computing(logic.as_is.code), set(found))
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
