// Where the keyboard was, so that what comes back has it there again (SC2). What has been made again is found by its ids.

/** Null: it was on nothing in `under`. What comes back puts it on the same thing in `now`, and says whether it could. */
export function held(under: HTMLElement): ((now: HTMLElement) => boolean) | null {
  const at = document.activeElement as HTMLElement | null;
  if (!at || !under.contains(at)) return null;
  const kind = at.classList[0], place = kind ? Array.from(under.querySelectorAll(`.${kind}`)).indexOf(at) : -1;
  const ids = Object.entries(at.dataset).map(([name, id]) => `[data-${name.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`)}="${id}"]`).join("");
  return (now) => {
    const same = at.isConnected && now.contains(at) ? at : ids ? now.querySelector<HTMLElement>(ids) : null;
    // gone for good: the next of its kind, which stands in its place
    const kin = same || place < 0 ? [] : Array.from(now.querySelectorAll<HTMLElement>(`.${kind}`));
    const to = same ?? kin[Math.min(place, kin.length - 1)];
    to?.focus({ preventScroll: true });
    return to !== undefined;
  };
}

/** A page come to for the first time starts at its title; one that has none, at its first heading or button that can be seen. */
export function toTitle(page: HTMLElement): void {
  const title = page.querySelector<HTMLElement>(".screen-title");
  for (const to of title ? [title] : Array.from(page.querySelectorAll<HTMLElement>("h1, h2, h3, button, a[href]"))) {
    if (to.matches("h1, h2, h3")) to.tabIndex = -1;
    to.focus({ preventScroll: true });
    if (document.activeElement === to) return;
  }
}
