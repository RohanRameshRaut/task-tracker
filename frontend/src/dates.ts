import type { Status } from "./types";

export type DueTone = "overdue" | "soon" | "later" | "done";

const DAY = 86_400_000;

function parseLocal(iso: string): Date {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d);
}

/** Human label + tone for a due date, relative to today (local time). */
export function describeDue(due: string, status: Status): { label: string; tone: DueTone } {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const days = Math.round((parseLocal(due).getTime() - today.getTime()) / DAY);
  const date = parseLocal(due).toLocaleDateString(undefined, { month: "short", day: "numeric" });

  if (status === "done") return { label: `Due ${date}`, tone: "done" };
  if (days < 0) return { label: `Overdue by ${-days} ${-days === 1 ? "day" : "days"}`, tone: "overdue" };
  if (days === 0) return { label: "Due today", tone: "soon" };
  if (days === 1) return { label: "Due tomorrow", tone: "soon" };
  if (days <= 3) return { label: `${days} days remaining`, tone: "soon" };
  return { label: `Due ${date}`, tone: "later" };
}
