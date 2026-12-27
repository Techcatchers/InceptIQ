// Client logging (PRD 16 §6): never console. Errors go to the API's POST /api/client-logs, which logs
// them as `ui.client_error`. Fire and forget: a failed log never breaks the page.
import type { Schemas } from "@/lib/api/client";
import { apiFetch } from "@/lib/api/fetch";
import type { paths } from "@/lib/api/schema";

/** Typed as one of the API's own paths, so the build fails if the route goes away. */
const CLIENT_LOGS = "/api/client-logs" satisfies keyof paths;
const MAX_FRAMES = 10;
/** A place in one of our own scripts, in any browser's stack: the path, line and column. */
const FRAME = /(\/_next\/[\w./~%-]{1,200})(?:\?[^\s:)]*)?:(\d{1,7}):(\d{1,7})/g;

/** Where an error happened, never what it says: a message can quote a person's data (PRD 16 §5). */
function report(error: unknown, where: string): Schemas["ClientErrorIn"] {
  const route = window.location.pathname.slice(0, 200); // the path only: query strings can carry IDs
  if (!(error instanceof Error)) return { kind: "NotAnError", where, route, frames: [] };
  const frames = [...(error.stack ?? "").matchAll(FRAME)]
    .slice(0, MAX_FRAMES)
    .map(([, file, line, column]) => `${file ?? ""}:${line ?? ""}:${column ?? ""}`);
  const kind = /^[$\w]{1,64}$/.test(error.name) ? error.name : "Error";
  return { kind, where, route, frames };
}

export function logClientError(error: unknown, where: string): void {
  void apiFetch(CLIENT_LOGS, {
    method: "POST",
    keepalive: true,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(report(error, where)),
  }).catch(() => undefined);
}
