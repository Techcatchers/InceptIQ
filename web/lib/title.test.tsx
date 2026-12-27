import { renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { useDocumentTitle } from "./title";

describe("useDocumentTitle", () => {
  it("leads with the parts, and puts the static title back after", () => {
    document.title = "InceptIQ";
    const { rerender, unmount } = renderHook(
      ({ parts }) => {
        useDocumentTitle(parts);
      },
      {
        initialProps: { parts: ["Comp plan FY27", "Home"] as string[] | null },
      },
    );
    expect(document.title).toBe("Comp plan FY27 · Home · InceptIQ");
    rerender({ parts: ["S&OP 2027", "Home"] });
    expect(document.title).toBe("S&OP 2027 · Home · InceptIQ");
    unmount();
    expect(document.title).toBe("InceptIQ");
  });

  it("leaves the static title alone with no parts", () => {
    document.title = "Requests · InceptIQ";
    renderHook(() => {
      useDocumentTitle(null);
    });
    expect(document.title).toBe("Requests · InceptIQ");
  });

  it("keeps its title when the route's own arrives later, and puts that one back", async () => {
    document.title = "InceptIQ";
    const { unmount } = renderHook(() => {
      useDocumentTitle(["Comp plan FY27", "Requests"]);
    });
    document.title = "Requests · InceptIQ"; // Next's streamed metadata
    await waitFor(() => {
      expect(document.title).toBe("Comp plan FY27 · Requests · InceptIQ");
    });
    unmount();
    expect(document.title).toBe("Requests · InceptIQ");
  });

  it("leaves a title set since by someone else alone on unmount", () => {
    document.title = "InceptIQ";
    const { unmount } = renderHook(() => {
      useDocumentTitle(["Comp plan FY27", "Home"]);
    });
    document.title = "CR-1042 · InceptIQ";
    unmount(); // before the observer runs: the newer title stays
    expect(document.title).toBe("CR-1042 · InceptIQ");
  });
});
