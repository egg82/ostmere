// The choices put on the page's root, where the stylesheets and the code read them. src/first.ts does it before the
// first paint; each page's entry then follows the device's setting while it is open.
import { chosen } from "./choices";

const STILL = "(prefers-reduced-motion: reduce)";

export function deviceStill(): boolean {
  return typeof window !== "undefined" && typeof window.matchMedia === "function" && window.matchMedia(STILL).matches;
}

export function apply(): void {
  const root = document.documentElement, picked = chosen();
  root.dataset["motion"] = picked.motion ?? (deviceStill() ? "off" : "on");
  root.style.setProperty("--ts", String(picked.size ?? 1));
  root.dataset["journal"] = picked.journal ?? "hand";
}

export function follow(): void {
  apply();
  window.matchMedia(STILL).addEventListener("change", apply);
}
