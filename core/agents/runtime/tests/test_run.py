"""``run`` on ADK with a scripted model (PRD 14 §4): one structured reply, one retry on
a schema failure with the error appended, then a ``SchemaInvalidError``."""

from collections.abc import Callable
from typing import Annotated, Any

import pytest
from litellm.exceptions import AuthenticationError, BadRequestError, RateLimitError
from pydantic import BaseModel, ConfigDict, StringConstraints

from core import llm
from core.agents.clip import clip, clipping
from core.agents.logiq import agent as logiq
from core.agents.logiq import linker, matcher, suggester, titler
from core.agents.protolab import agent as protolab
from core.agents.runtime.run import (
    AgentSpec,
    SchemaInvalidError,
    fixed_keys,
    run,
    unfenced,
)
from core.agents.testing import scripted, scripted_by_alias
from core.logging import captured

pytestmark = pytest.mark.anyio


class Reply(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer: str


class Sampled(BaseModel):
    """A reply holding an object whose keys its schema can't name."""

    model_config = ConfigDict(extra="forbid")
    record: dict[str, int]


SPEC = AgentSpec(name="probe", version="0.0.1", model="workhorse", output_schema=Reply)
FREE = AgentSpec(name="free", version="0.0.1", model="workhorse", output_schema=Sampled)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


async def test_one_valid_reply(monkeypatch: pytest.MonkeyPatch) -> None:
    with scripted(monkeypatch, ['{"answer": "yes"}']) as calls:
        result = await run(SPEC, "Answer {in JSON}.", "Is it?")
    assert (result.output.answer, result.attempts, result.meter.calls) == ("yes", 1, 1)
    assert len(calls) == 1


async def test_an_invalid_reply_is_retried_with_the_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with scripted(monkeypatch, ["not json", '{"answer": "ok"}']) as calls:
        result = await run(SPEC, "Answer.", "Is it?")
    assert (result.output.answer, result.attempts) == ("ok", 2)
    retried = str(calls[1]["messages"])
    assert "didn't match the required JSON schema" in retried


async def test_two_invalid_replies_raise(monkeypatch: pytest.MonkeyPatch) -> None:
    with (
        scripted(monkeypatch, ['{"nope": 1}', "[]"]),
        pytest.raises(SchemaInvalidError) as raised,
    ):
        await run(SPEC, "Answer.", "Is it?")
    assert raised.value.meter.calls == 2


async def test_a_fenced_reply_parses_and_no_tool_is_forced(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An alias that takes no schema sends no ``response_format`` and forces no tool: the
    prompt alone asks for the JSON, and a reply wrapped in a ```json fence parses."""
    monkeypatch.setattr(llm, "native_schema", lambda _alias: False)  # pyright: ignore[reportUnknownLambdaType, reportUnknownArgumentType]
    with scripted(monkeypatch, ['```json\n{"answer": "yes"}\n```']) as calls:
        result = await run(SPEC, "Answer.", "Is it?")
    assert (result.output.answer, result.attempts) == ("yes", 1)
    assert calls[0].get("response_format") is None
    assert calls[0].get("tool_choice") is None


def _strict(output: Reply) -> str | None:
    return None if output.answer == "good" else "only good answers"


def _waivable(output: Reply) -> str | None:
    return None if output.answer != "broken" else "broken"


async def test_a_waivable_first_reply_is_kept_when_the_retry_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A first reply that failed ``check`` but passes ``last`` isn't lost to a retry
    that fails: it comes back with ``attempts`` 2, for the caller to waive."""
    script = ['{"answer": "fine"}', '{"answer": "broken"}']
    with scripted(monkeypatch, script):
        result = await run(SPEC, "Answer.", "Is it?", check=_strict, last=_waivable)
    assert (result.output.answer, result.attempts) == ("fine", 2)
    with scripted(monkeypatch, ['{"answer": "fine"}', '{"answer": "ok"}']):
        result = await run(SPEC, "Answer.", "Is it?", check=_strict, last=_waivable)
    assert result.output.answer == "ok"  # a retry that passes ``last`` wins
    with (
        scripted(monkeypatch, ['{"answer": "broken"}', "[]"]),
        pytest.raises(SchemaInvalidError),
    ):
        await run(SPEC, "Answer.", "Is it?", check=_strict, last=_waivable)


def _failing(error: Exception) -> Callable[[], str]:
    def reply() -> str:
        raise error

    return reply


BUSY = RateLimitError("20 a day", "gemini", "m")


async def test_a_waivable_first_reply_is_kept_when_the_retrys_call_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """SIM-0015: a run whose first reply could stand was lost, since the model hit its
    limit on the retry."""
    with (
        scripted(monkeypatch, ['{"answer": "fine"}', _failing(BUSY)]),
        captured() as logs,
    ):
        result = await run(SPEC, "Answer.", "Is it?", check=_strict, last=_waivable)
    assert (result.output.answer, result.attempts) == ("fine", 2)
    assert len(result.refused) == 1  # why the first was asked again
    (failed,) = [x for x in logs if x["event"] == "agent.retry" and "error" in x]
    assert failed["error"] == {"kind": "RateLimitError"}


@pytest.mark.parametrize(
    ("first", "error"),
    [
        ('{"answer": "broken"}', BUSY),  # nothing worth keeping
        ('{"answer": "fine"}', AuthenticationError("bad key", "gemini", "m")),
        ('{"answer": "fine"}', ValueError("a bug, not a busy model")),
    ],
)
async def test_any_other_failed_retry_raises(
    monkeypatch: pytest.MonkeyPatch, first: str, error: Exception
) -> None:
    with scripted(monkeypatch, [first, _failing(error)]), pytest.raises(type(error)):
        await run(SPEC, "Answer.", "Is it?", check=_strict, last=_waivable)


async def test_an_enclosing_meter_sees_the_runs_own(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``run`` meters itself; a caller's meter around it (an eval case's) adds up the
    same calls, tokens and cost rather than reading 0."""
    replies = {"workhorse": ["not json", '{"answer": "ok"}']}
    with scripted_by_alias(monkeypatch, replies), llm.metered() as outer:
        result = await run(SPEC, "Answer.", "Is it?")
    assert outer == result.meter
    assert (outer.calls, outer.tokens_in > 0, outer.tokens_out > 0) == (2, True, True)
    assert outer.cost_microusd > 0  # the alias's price in config/models.yaml


def test_an_object_with_prose_around_it_is_read() -> None:
    """0.6.1, SIM-0035: from the first ``{`` to the last ``}`` when the text isn't
    JSON; JSON as it is stays as it is, and the schema still validates."""
    assert unfenced('Here it is:\n{"answer": "yes"}\nDone.') == '{"answer": "yes"}'
    assert unfenced("[1, 2]") == "[1, 2]"
    assert unfenced("no object at all") == "no object at all"


async def test_two_failed_replies_carry_their_shapes_never_their_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with (
        scripted(monkeypatch, ["  ", "not json"]),  # blank: "" would call out
        pytest.raises(SchemaInvalidError) as raised,
    ):
        await run(SPEC, "Answer.", "Is it?")
    shapes = raised.value.shapes
    assert [s.chars for s in shapes] == [0, len("not json")]
    assert all(s.finish == "STOP" for s in shapes)


async def test_an_opted_in_alias_gets_the_schema(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``config/models.yaml``'s ``native_schema``: only an alias it lists sends
    ``response_format``; the reply is validated in code all the same."""
    with scripted(monkeypatch, ["not json", '{"answer": "yes"}']) as calls:
        result = await run(SPEC, "Answer.", "Is it?")
    assert (result.output.answer, result.attempts) == ("yes", 2)
    sent = calls[0]["response_format"]
    assert sent["json_schema"]["schema"]["properties"]["answer"]["type"] == "string"


async def test_a_reply_with_free_form_keys_is_left_to_the_prompt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Held to such a schema, a provider returns the object empty and no error."""
    with scripted(monkeypatch, ['{"record": {"amount": 1}}']) as calls:
        result = await run(FREE, "Answer.", "Is it?")
    assert result.output.record == {"amount": 1}
    assert calls[0].get("response_format") is None


@pytest.mark.parametrize(
    ("spec", "fixed"),
    [
        (protolab.LOGIC[0], True), (protolab.EVALUATE, True), (titler.TITLER, True),
        (linker.LINKER, True), (matcher.MATCHER, True), (suggester.SUGGESTER, True),
        (protolab.FRAME, False), (protolab.CASES["crosscheck"], False),
        (logiq.CLARIFIER, False), (logiq.EXPLORER, False),
    ],
    ids=lambda value: value.name if isinstance(value, AgentSpec) else "",
)  # fmt: skip
def test_which_agents_replies_name_every_key(
    spec: AgentSpec[Any], *, fixed: bool
) -> None:
    assert fixed_keys(spec.output_schema.model_json_schema()) is fixed


def _fails(error: type[BadRequestError] | type[RateLimitError]) -> Callable[[], str]:
    def reply() -> str:
        raise error("schema has too many states", "probe", "probe")

    return reply


async def test_a_refused_schema_is_asked_for_by_the_prompt_alone(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A provider that can't take the schema (400) gets the same request without it,
    and the log says so: a model with no such support still works."""
    with (
        captured() as lines,
        scripted(monkeypatch, [_fails(BadRequestError), '{"answer": "yes"}']) as calls,
    ):
        result = await run(SPEC, "Answer.", "Is it?")
    assert (result.output.answer, result.attempts) == ("yes", 1)
    assert calls[0]["response_format"]
    assert calls[1].get("response_format") is None
    assert [
        line["attrs"] for line in lines if line["event"] == "agent.schema_refused"
    ] == [{"agent": "probe", "model": "workhorse"}]


@pytest.mark.parametrize(
    ("spec", "error"),
    [
        pytest.param(SPEC, RateLimitError, id="busy, not refused"),
        pytest.param(FREE, BadRequestError, id="no schema was sent"),
    ],
)
async def test_any_other_failure_is_not_asked_again(
    monkeypatch: pytest.MonkeyPatch,
    spec: AgentSpec[Any],
    error: type[BadRequestError] | type[RateLimitError],
) -> None:
    with scripted(monkeypatch, [_fails(error)]) as calls, pytest.raises(error):
        await run(spec, "Answer.", "Is it?")
    assert len(calls) == 1


class Said(BaseModel):
    text: Annotated[str, StringConstraints(max_length=12), clipping(12)]


def test_prose_is_clipped_at_a_word_with_no_ellipsis() -> None:
    assert clip("Pays the new rate", 12) == "Pays the new"
    assert clip("Pays, then rates", 12) == "Pays, then"  # its comma dropped too
    assert clip("Unbreakableword", 12) == "Unbreakablew"  # no space: cut at the cap
    assert clip("Short", 12) == "Short"


async def test_only_the_accepted_replys_clips_are_counted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spec = AgentSpec(name="probe", version="0", model="workhorse", output_schema=Said)
    long = '{"text": "Pays the new rate on net"}'

    def once(output: Said) -> str | None:
        once.calls += 1  # type: ignore[attr-defined]
        return "again" if once.calls == 1 else None  # type: ignore[attr-defined]

    once.calls = 0  # type: ignore[attr-defined]
    with scripted(monkeypatch, [long, '{"text": "Pays"}']):
        result = await run(spec, "Answer.", "Is it?", check=once)
    assert (result.output.text, result.clipped) == ("Pays", ())
    with scripted(monkeypatch, [long]):
        result = await run(spec, "Answer.", "Is it?")
    assert (result.output.text, result.clipped) == ("Pays the new", ("text",))


async def test_a_retry_logs_its_fixed_kind_never_the_problem(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def no_maybe(output: Reply) -> str | None:
        return "it said maybe-SECRET" if output.answer == "maybe" else None

    replies = [
        "not json SECRET",
        '{"answer": "ok"}',
        '{"answer": "maybe"}',
        '{"answer": "yes"}',
    ]
    with scripted(monkeypatch, replies), captured() as lines:
        await run(SPEC, "Answer.", "Is it?")
        await run(SPEC, "Answer.", "Is it?", check=no_maybe)
    retries = [line for line in lines if line["event"] == "agent.retry"]
    assert [r["attrs"] for r in retries] == [
        {"agent": "probe", "model": "workhorse", "kind": kind, "attempt": 2}
        for kind in ("schema_invalid", "check_refused")
    ]
    assert "SECRET" not in str(lines)
