// The choices put on the page's root, where the stylesheets and the code read them. src/first.ts does it before the
// first paint; each page's entry then follows the device's setting while it is open.
import { chosen } from "./choices";

const STILL = "(prefers-reduced-motion: reduce)";

export function deviceStill(): boolean {
  return typeof window !== "undefined" && typeof window.matchMedia === "function" && window.matchMedia(STILL).matches;
}

export function apply(): void {
  document.documentElement.dataset["motion"] = chosen().motion ?? (deviceStill() ? "off" : "on");
}

export function follow(): void {
  apply();
  window.matchMedia(STILL).addEventListener("change", apply);
}
