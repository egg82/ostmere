// Where the lesson note stands (ui/lessons/lessonspot.ts), on the mix editor at a phone's 390x844 with the bar step's
// control: the spots beside the bar each cover a control (Run until below it, the name row above it), the bottom
// corner covers the tab bar, and the editor's own free band under its rows covers nothing. The note must take that
// band, not lie over Run until. Boxes are the headless render's, measured.
import { pickSpot } from "../../../src/ui/lessons/lessonspot";

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const box = (left: number, top: number, right: number, bottom: number) => ({ left, top, right, bottom, width: right - left, height: bottom - top });
const meets = (a: ReturnType<typeof box>, b: ReturnType<typeof box>): boolean => Math.min(a.right, b.right) > Math.max(a.left, b.left) && Math.min(a.bottom, b.bottom) > Math.max(a.top, b.top);

const W = 358;
const H = 121;
const bar = box(16, 159, 374, 201);
const tabs = box(0, 782, 390, 844);
const taps = [box(57, 103, 259, 142), box(267, 100, 328, 144), box(336, 103, 374, 142), box(181, 147, 209, 191), box(16, 278, 118, 316), box(339, 336, 374, 372), box(339, 408, 374, 443)];

const spot = pickSpot({ target: bar, card: undefined, w: W, h: H, vw: 390, vh: 844, covered: [tabs], taps });
const note = box(spot.left, spot.top, spot.left + W, spot.top + H);
expect("the note covers no control of the editor", taps.filter((t) => meets(note, t)).length, 0);
expect("nor the tab bar", meets(note, tabs), false);
expect("and stays in the window", note.bottom <= 844 && note.top >= 0, true);
