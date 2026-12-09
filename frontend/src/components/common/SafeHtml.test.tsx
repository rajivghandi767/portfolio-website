import { render, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { SafeHtml } from "./SafeHtml";

describe("SafeHtml", () => {
  it("strips script tags and inline event handlers while preserving safe markup", async () => {
    const dirty =
      '<p>Hello <strong>world</strong></p><script>window.__xss = 1;</script><img src="https://example.com/a.png" onerror="window.__xss = 2" />';

    const { container } = render(<SafeHtml html={dirty} />);

    await waitFor(() => {
      expect(container.querySelector("strong")?.textContent).toBe("world");
    });

    expect(container.querySelector("script")).toBeNull();
    expect(container.querySelector("img")?.getAttribute("onerror")).toBeNull();
  });

  it("adds target=_blank and rel=noopener noreferrer to external links when enabled", async () => {
    const html = '<a href="https://example.org/docs">External</a>';
    const { container } = render(
      <SafeHtml html={html} openExternalLinksInNewTab />,
    );

    await waitFor(() => {
      const link = container.querySelector("a");
      expect(link?.getAttribute("target")).toBe("_blank");
      expect(link?.getAttribute("rel")).toBe("noopener noreferrer");
    });
  });
});
