// A button that changes the size of the text around it stays under the finger (SC79): the sheet, or the popup, is scrolled
// and then moved so that the button doesn't. It goes back to its own place once another row is opened, or it is shut.

const HELD = ["left", "width", "right", "margin", "top"] as const;

export function letGo(panel: HTMLElement): void {
  for (const side of HELD) panel.style[side] = "";
}

export function holdUnder(panel: HTMLElement, under: HTMLElement, change: () => void): void {
  const was = under.getBoundingClientRect(), box = panel.getBoundingClientRect();
  Object.assign(panel.style, { left: `${box.left}px`, width: `${box.width}px`, right: "auto", margin: "0" });
  change();
  const need = was.top - under.getBoundingClientRect().top, scrolled = panel.scrollTop;
  panel.scrollTop = scrolled - need;
  const rest = need - (scrolled - panel.scrollTop);
  if (Math.abs(rest) >= 1) panel.style.top = `${panel.getBoundingClientRect().top + rest}px`;
}
