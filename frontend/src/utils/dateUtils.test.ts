import { describe, test, expect } from "vitest";
import { formatPostDate } from "./dateUtils";

describe("formatPostDate", () => {
  test("returns null for empty or invalid date values", () => {
    expect(formatPostDate(undefined)).toBeNull();
    expect(formatPostDate(null)).toBeNull();
    expect(formatPostDate("")).toBeNull();
    expect(formatPostDate("not-a-date")).toBeNull();
  });

  test("formats valid ISO dates cleanly", () => {
    const formatted = formatPostDate("2026-06-15T12:00:00Z", "short");
    expect(formatted).not.toBeNull();
    expect(formatted?.iso).toBe("2026-06-15T12:00:00.000Z");
    expect(formatted?.display).toContain("2026");
  });
});
