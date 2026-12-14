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

  it("shows the remaining-days reminder for a task due in three days", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date(2030, 0, 10, 12));
    expect(describeDue("2030-01-13", "todo")).toEqual({ label: "3 days remaining", tone: "soon" });
  });

  it("shows how long a task has been overdue", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date(2030, 0, 10, 12));
    expect(describeDue("2030-01-07", "todo")).toEqual({ label: "Overdue by 3 days", tone: "overdue" });
  });
});
