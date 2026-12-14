import { afterEach, describe, expect, it, vi } from "vitest";
import { describeDue } from "./dates";

describe("describeDue", () => {
  afterEach(() => vi.useRealTimers());

  it("labels a task due today", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date(2030, 0, 10, 12));
    expect(describeDue("2030-01-10", "todo")).toEqual({ label: "Due today", tone: "soon" });
  });

  it("labels a task due tomorrow", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date(2030, 0, 10, 12));
    expect(describeDue("2030-01-11", "todo")).toEqual({ label: "Due tomorrow", tone: "soon" });
  });

  it("marks completed tasks independently of overdue date", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date(2030, 0, 10, 12));
    expect(describeDue("2030-01-01", "done").tone).toBe("done");
  });
});
