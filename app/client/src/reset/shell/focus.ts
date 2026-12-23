// Where the keyboard was, so that what comes back has it there again (SC2). What has been made again is found by its ids.

/** Null: it was on nothing in `under`. What comes back puts it on the same thing in `now`, and says whether it could. */
export function held(under: HTMLElement): ((now: HTMLElement) => boolean) | null {
  const at = document.activeElement as HTMLElement | null;
  if (!at || !under.contains(at)) return null;
  const ids = Object.entries(at.dataset).map(([name, id]) => `[data-${name.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`)}="${id}"]`).join("");
  return (now) => {
    const to = at.isConnected && now.contains(at) ? at : ids ? now.querySelector<HTMLElement>(ids) : null;
    to?.focus({ preventScroll: true });
    return to !== null;
  };
}

/** A page come to for the first time starts at its title. */
export function toTitle(page: HTMLElement): void {
  const title = page.querySelector<HTMLElement>(".screen-title");
  if (!title) return;
  title.tabIndex = -1;
  title.focus({ preventScroll: true });
}
