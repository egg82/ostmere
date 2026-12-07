// The first-show lines (game/lessons/firstlines.ts): each is a one-step read lesson on the thing it teaches. The wait line
// carries the trigger for the title it wears, and the tired chip carries its own; the lessons start on those and nowhere else.
import { install } from "../../fake-dom";
import { testContext } from "../../context";
import { fixtureContent } from "../../../fixtures/content";
import { fixtureStep } from "../../../fixtures/steps";
import type { Goal } from "../../../src/api/types";
import { Catalog } from "../../../src/game/page/catalog";
import { FIRST_LINES, TIRED, WAIT_LATER, WAIT_NEW } from "../../../src/game/lessons/firstlines";
import { LESSONS, mayStart } from "../../../src/game/lessons/lessons";
import { Keeps } from "../../../src/game/account/keeps";
import { keepsOf, NEW_FLAT } from "../../kept";
import { Story } from "../../../src/ui/story/story";
import { WaitLine } from "../../../src/ui/story/waitline";

install();

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const catalog = new Catalog(fixtureContent);
const AT = 100, DAY = 86400;
const mid = fixtureStep("mid", AT).view;
const clock = (at: number): Goal => ({ kind: "clock", store: null, card: null, skill: null, target: 0, value: null, at, feeds: [], stopped: false });
const teach = (at: number): string | undefined => {
  const w = new WaitLine(testContext(undefined, catalog).ctx);
  w.update({ ...mid, goals: [clock(at)] });
  w.tick(AT);
  return w.root.dataset["teach"];
};

expect("the three lessons are in the list the runner reads", FIRST_LINES.every((l) => LESSONS.includes(l)), true);
expect("a clock under a day: the something new title's trigger", teach(AT + 3600), "wait-new");
expect("a clock a day or more off: the further on title's", teach(AT + DAY), "wait-later");
const words = (id: string): string => { const l = FIRST_LINES.find((x) => x.id === id)!; return l.steps[0]!.line(catalog, {}); };
expect("each lesson's line is its key's text", [words(WAIT_NEW), words(WAIT_LATER), words(TIRED)],
  ["ui.lesson.wait_new", "ui.lesson.wait_later", "ui.lesson.tired"].map((k) => catalog.text.get(k)));
expect("each may start; one kept (done or skipped) never again", [mayStart(FIRST_LINES[0]!, mid, new Keeps()), mayStart(FIRST_LINES[0]!, mid, keepsOf({ ...NEW_FLAT, lessons: [WAIT_NEW] }))], [true, false]);

{
  const story = new Story(testContext(undefined, catalog).ctx);
  story.update({ ...mid, chips: ["cold", "tired"], chips_seen: ["cold", "tired"] }, null);
  const marked = Array.from(story.head.querySelectorAll<HTMLElement>(".chip"), (n) => [n.dataset["tone"], n.dataset["teach"]]);
  expect("only the tired chip carries the trigger", marked.filter(([, t]) => t !== undefined), [["tired", "tired"]]);
}
