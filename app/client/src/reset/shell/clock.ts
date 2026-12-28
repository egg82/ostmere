// The story's clock between two views, and lengths of time as the player reads them.
import type { View } from "./screen";

/** Seconds since the save began, `sinceMs` after the view came. */
export const storyNow = (view: View, sinceMs: number): number => view.at + Math.floor(sinceMs / 1000);

const said = (n: number, unit: "second" | "minute" | "hour" | "day", unitDisplay: "long" | "narrow" = "long"): string => new Intl.NumberFormat("en", { style: "unit", unit, unitDisplay }).format(n);

export const days = (n: number): string => said(n, "day");
export const hoursOf = (n: number): string => said(n, "hour");

/** A guess, in one unit: seconds under a minute, as "3s", minutes under an hour, hours under two days, then days. Never nought, because what is over isn't counted down. */
export function span(seconds: number): string {
  if (seconds < 60) return said(Math.max(1, Math.round(seconds)), "second", "narrow");
  const minutes = Math.round(seconds / 60), hours = Math.round(seconds / 3600);
  if (minutes < 60) return said(minutes, "minute");
  if (hours < 48) return said(hours, "hour");
  return days(Math.round(seconds / 86_400));
}

/** A countdown as it ticks, its two largest units: "6m 58s", "1h 5m", and from two days "2d 3h". Rounded up, so it isn't nought before its moment. */
export function ticking(seconds: number): string {
  const s = Math.ceil(seconds), short = (n: number, unit: "second" | "minute" | "hour" | "day"): string => said(Math.floor(n), unit, "narrow");
  if (s < 60) return short(s, "second");
  if (s < 3600) return `${short(s / 60, "minute")} ${short(s % 60, "second")}`;
  const long = s >= 172_800, whole = long ? Math.ceil(s / 3600) : Math.floor(s / 3600), rest = long ? whole % 24 : Math.floor((s % 3600) / 60);
  return [long ? short(whole / 24, "day") : short(whole, "hour"), ...(rest > 0 ? [short(rest, long ? "hour" : "minute")] : [])].join(" ");
}

/** A length as a tile says it, and the head and the strip (SC23): short, as "45s", "5m", "6m 15s", "1h 15m" or "2d 3h", and never
 * "5m 0s", since nothing counts it down. What counts down is `counted`; words are for the opened card and a sentence: `lasting`. */
export function tileTime(seconds: number): string {
  const s = Math.ceil(seconds);
  return s >= 60 && s < 3600 && s % 60 === 0 ? said(s / 60, "minute", "narrow") : ticking(s);
}

/** How long a job lasts, as the opened card and a sentence say it: one unit where that is true, as "40 minutes" or "2 hours", else its two largest, as `ticking` writes them (869). */
export function lasting(seconds: number): string {
  const s = Math.ceil(seconds);
  if (seconds < 60) return span(seconds);
  if (s < 3600) return s % 60 === 0 ? span(s) : ticking(s);
  if (s < 172_800) return s % 3600 < 60 ? span(s - s % 3600) : ticking(s);
  return Math.ceil(s / 3600) % 24 === 0 ? span(s) : ticking(s);
}

/** What a job has left while it runs, always as it ticks: a full minute in words is wider, and the tile would jump at each. */
export const counted = (seconds: number): string => ticking(Math.max(1, seconds));
