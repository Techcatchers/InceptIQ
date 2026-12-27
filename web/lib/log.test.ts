import { http, HttpResponse } from "msw";
import { afterEach, describe, expect, it, vi } from "vitest";
import { server } from "@/test/msw";
import { logClientError } from "./log";

/** What the browser sent for this error. */
async function sent(error: unknown): Promise<unknown> {
  const body = new Promise<unknown>((resolve) => {
    server.use(
      http.post("/api/client-logs", async ({ request }) => {
        resolve(await request.json());
        return new HttpResponse(null, { status: 204 });
      }),
    );
  });
  logClientError(error, "test");
  return body;
}

function thrown(name: string, stack: string): Error {
  return Object.assign(new Error("Maria Lopez isn't a number"), { name, stack });
}

describe("logClientError", () => {
  afterEach(() => {
    window.history.replaceState(null, "", "/");
  });

  // The same error, as each browser writes its stack.
  it.each([
    [
      "Chrome and Edge",
      "TypeError: Maria Lopez isn't a number\n" +
        "    at o (https://iq.example.com/_next/static/chunks/0_5q2bcwx3saq.js:1:2345)\n" +
        "    at https://iq.example.com/_next/static/chunks/0x~a.js?dpl=9:12:7",
    ],
    [
      "Safari and Firefox",
      "o@https://iq.example.com/_next/static/chunks/0_5q2bcwx3saq.js:1:2345\n" +
        "@https://iq.example.com/_next/static/chunks/0x~a.js?dpl=9:12:7",
    ],
  ])("sends where it happened, never what it says (%s)", async (_, stack) => {
    window.history.replaceState(null, "", "/requests/?cr=CR-1042");
    expect(await sent(thrown("TypeError", stack))).toEqual({
      kind: "TypeError",
      where: "test",
      route: "/requests/", // no query
      frames: ["/_next/static/chunks/0_5q2bcwx3saq.js:1:2345", "/_next/static/chunks/0x~a.js:12:7"],
    });
  });

  it("sends at most ten places, all in our own scripts", async () => {
    const ours = "at f (https://iq.example.com/_next/a.js:1:2)\n".repeat(30);
    const body = await sent(thrown("Error", `at x (chrome-extension://abc/b.js:1:2)\n${ours}`));
    expect(body).toMatchObject({ frames: Array(10).fill("/_next/a.js:1:2") });
  });

  it("names what isn't an error, or has an odd name, without quoting it", async () => {
    expect(await sent("Maria Lopez")).toMatchObject({ kind: "NotAnError", frames: [] });
    expect(await sent(thrown("Maria Lopez", ""))).toMatchObject({ kind: "Error", frames: [] });
  });

  it("never throws when the log endpoint fails", async () => {
    const failed = vi.fn();
    server.use(
      http.post("/api/client-logs", () => {
        failed();
        return HttpResponse.error();
      }),
    );
    expect(() => {
      logClientError(new Error("boom"), "test");
    }).not.toThrow();
    await vi.waitFor(() => {
      expect(failed).toHaveBeenCalled();
    });
  });
});
