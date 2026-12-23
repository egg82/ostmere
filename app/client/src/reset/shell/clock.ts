// The story's clock between two views, and lengths of time as the player reads them.
import type { View } from "./screen";

/** Seconds since the save began, `sinceMs` after the view came. */
export const storyNow = (view: View, sinceMs: number): number => view.at + Math.floor(sinceMs / 1000);

const said = (n: number, unit: "second" | "minute" | "hour" | "day", unitDisplay: "long" | "narrow" = "long"): string => new Intl.NumberFormat("en", { style: "unit", unit, unitDisplay }).format(n);

export const days = (n: number): string => said(n, "day");

/** One unit: seconds under a minute, as "3s", minutes under an hour, hours under two days, then days. Never nought, because what is over isn't counted down. */
export function span(seconds: number): string {
  if (seconds < 60) return said(Math.max(1, Math.round(seconds)), "second", "narrow");
  const minutes = Math.round(seconds / 60), hours = Math.round(seconds / 3600);
  if (minutes < 60) return said(minutes, "minute");
  if (hours < 48) return said(hours, "hour");
  return days(Math.round(seconds / 86_400));
}
