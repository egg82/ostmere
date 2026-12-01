// The writer's arrival lines (contract/town/people.txt, "PEOPLE"; Opened.written; game/town/people.ts DayMentions.use): a
// day's joined mention is worded by the arrival line the save opened with while the day counts what the line was
// written for, and by its band line otherwise; a leaving is never; a screen redrawn for a deploy keeps the lines.
import { install } from "../../fake-dom";
import { dayOneStep } from "../../../fixtures/game/story/dayone";
import { fixtureContent } from "../../../fixtures/content";
import type { PastLine, WrittenLine } from "../../../src/api/types";
import { Catalog } from "../../../src/game/page/catalog";
import { Keeps, NEW_SAVE } from "../../../src/game/account/keeps";
import { Screen } from "../../../src/ui/screen";

install();
Object.assign(globalThis, { ResizeObserver: class { observe(): void { /* no layout here */ } } });

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const catalog = new Catalog(fixtureContent);
const text = (key: string): string => catalog.text.get(key);
const WROTE = "[fixture] written for two.";
const two: WrittenLine = { kind: "arrival", day: 0, count: 2, text: WROTE };
const past = (key: string, at: number, n: number): PastLine => ({ n, at, key });
const cameTwo = [past("people.joined.mason", 1800, 0), past("people.joined.helper", 1900, 1)];

function opened(history: PastLine[], written: WrittenLine[]): Screen {
  const screen = new Screen(catalog, () => undefined, () => Promise.resolve(null), new Keeps({ save: NEW_SAVE }));
  document.body.replaceChildren(screen.root);
  screen.restore(history, [], written);
  screen.show(dayOneStep("landed", 2500));
  (screen.root.querySelector("button[data-tab=\"book\"]") as HTMLButtonElement).click();
  return screen;
}

const texts = (n: Element | null | undefined, sel: string): string[] => [...(n?.querySelectorAll(sel) ?? [])].map((x) => x.textContent ?? "");
const chronicle = (s: Screen): string[] => texts(s.root.querySelector("ol.chron-all"), ".chron-text");
const strip = (s: Screen): string[] => texts(s.root.querySelector("ol.lines"), "li");

{
  const s = opened(cameTwo, [two]);
  expect("the day's mention is the written line in the chronicle", chronicle(s).includes(WROTE), true);
  expect("and in the strip, once", strip(s).filter((t) => t === WROTE).length, 1);
  expect("and the band line is not drawn", [...chronicle(s), ...strip(s)].includes(text("came.few")), false);
  expect("a redrawn screen carries the line", s.carried.written, [two]);
}
{
  const s = opened(cameTwo, [{ ...two, count: 3 }]);
  expect("a line written for another count leaves the band line", [chronicle(s).includes(text("came.few")), chronicle(s).includes(WROTE)], [true, false]);
}
{
  const s = opened(cameTwo, [{ ...two, day: 1 }]);
  expect("a line for another day leaves the band line", chronicle(s).includes(text("came.few")), true);
}
{
  const s = opened(cameTwo, [{ ...two, kind: "quest" }]);
  expect("a line of another kind leaves the band line", [chronicle(s).includes(text("came.few")), chronicle(s).includes(WROTE)], [true, false]);
}
{
  const s = opened([past("people.left.mason", 1800, 0)], [{ ...two, count: 1 }]);
  expect("a leaving is worded by its band, never an arrival line", [chronicle(s).includes(text("went.one")), chronicle(s).includes(WROTE)], [true, false]);
}
{
  const s = opened(cameTwo.slice(0, 1), [{ ...two, count: 1 }]);
  s.show({ ...dayOneStep("landed", 2600), lines: [{ at: 2550, seq: 0, key: "people.joined.helper", card: null, opens_beat: false }] }, true);
  expect("a later Step that adds to the day rewords it by its band", chronicle(s).filter((t) => t === text("came.few") || t === WROTE), [text("came.few")]);
}
