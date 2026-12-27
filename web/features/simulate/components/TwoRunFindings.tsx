"use client";

// The two-run summary's findings: the evaluator's scoring didn't
// come back (where both runs agree code chose; where they differ LOGIQ asked), one run stood alone,
// a system is from one run because the other was refused there, or a run's today leaves out
// something today's code reads.
import { andList } from "@/features/requests/question-words";
import { Ban, CircleDashed } from "@/ui/icons";
import { useSimulateView } from "../context";
import type { CrSimulation } from "../schemas";
import { labelOf, oneRun, openCalls, scored } from "../two-runs";

const FINDING =
  "bg-surface border-hairline flex items-start gap-2 rounded-md border px-3 py-2 max-w-[80ch]";

/** The evaluator's scores didn't come back: picks made, none scored, two runs, and not still
 * scoring (§12.15). */
const scoresMissing = (sim: CrSimulation) =>
  sim.picks.length > 0 && !scored(sim) && !oneRun(sim) && sim.phase !== "evaluating";

/** What each run's today leaves out (the `today` check), one line per run, or one for both. */
function todayGaps(sim: CrSimulation) {
  const gaps = sim.runs.flatMap((r) => {
    const said = (r.systems ?? []).flatMap((s) =>
      s.checks.filter((c) => c.check === "today" && !c.ok).map((c) => c.detail),
    );
    return said.length ? [{ label: r.label, said: `${[...new Set(said)].join(". ")}.` }] : [];
  });
  const [first, second] = gaps;
  if (first && second && first.said === second.said) return [{ ...first, label: "Both runs" }];
  return gaps;
}

/** The findings under the facts: no scores, one run, a refusal per system, or a gap in today. */
export function TwoRunFindings() {
  const { sim } = useSimulateView();
  const asked = openCalls(sim).flatMap((p) => (p.question ? [p.question.label] : []));
  const singles = sim.matrix?.single_systems ?? [];
  const items: { key: string; icon: typeof Ban; lead: string; rest: string }[] = [];
  if (scoresMissing(sim))
    items.push({
      key: "scores",
      icon: CircleDashed,
      lead: "The evaluator's scoring didn't come back.",
      rest: `Where both runs' figures agree, code chose the run with more checks passed. Where they differ, nothing is decided${asked.length ? `: LOGIQ asked you, as ${andList(asked)}` : ""}.`,
    });
  if (oneRun(sim)) {
    const alone = sim.runs.find((r) => r.picked_for?.length);
    items.push({
      key: "one",
      icon: Ban,
      lead: `Every figure is from ${alone?.label ?? "one run"} alone.`,
      rest: "The other run didn't finish, so nothing was cross-checked; its own cases still ran on this run's code. Re-run to check it again.",
    });
  } else
    for (const s of singles)
      items.push({
        key: s,
        icon: Ban,
        lead: `${labelOf(sim, s)} is from one run, not cross-checked.`,
        rest: "The other run was refused there; its figures for that system aren't counted.",
      });
  for (const { label, said } of todayGaps(sim))
    items.push({
      key: `today-${label}`,
      icon: CircleDashed,
      lead: `${label}: today may be incomplete.`,
      rest: `${said} Check today's figures before you approve.`,
    });
  if (!items.length) return null;
  return (
    <ul aria-label="Findings" className="grid gap-2">
      {items.map(({ key, icon: Icon, lead, rest }) => (
        <li key={key} className={FINDING}>
          <Icon aria-hidden="true" className="text-ink-muted mt-0.5 size-4 shrink-0" />
          <p className="min-w-0">
            <strong className="font-semibold">{lead}</strong> {rest}
          </p>
        </li>
      ))}
    </ul>
  );
}
