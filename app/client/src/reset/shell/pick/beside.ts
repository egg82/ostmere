// Where the list of mixes hangs from its button: under it while all its rows fit there, else on the side with more room, as high
// as that side of the screen allows. It scrolls in itself past that.
const EDGE = 4;

export function beside(panel: HTMLElement, button: HTMLElement, gap: number): void {
  const by = button.getBoundingClientRect(), tall = panel.scrollHeight + panel.offsetHeight - panel.clientHeight;
  const under = window.innerHeight - by.bottom - gap - EDGE, over = by.top - gap - EDGE;
  const down = tall <= under || under >= over;
  panel.style.top = down ? `${by.bottom + gap}px` : "auto";
  panel.style.bottom = down ? "auto" : `${window.innerHeight - by.top + gap}px`;
  panel.style.maxHeight = `${down ? under : over}px`;
}
