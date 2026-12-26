// While a note is up the card to tap next gives its light up to the note's thing (SC53). Edit keeps its own, at every place it stands,
// until the stopped mix is saved (SC43).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../src/api/reset";
import { RAIL, UPRIGHT } from "../../../src/ui/layout";
import type { FakeEl } from "../../fake-dom";
import { page, payload, type Page } from "../page";

const base = payload<Wire["Shown"]>("first_day").view;
const card = base.cards[1]!;
const parts = [{ kind: "card" as const, card: card.card, share: 10_000, name: card.name, finished: false }];
const retired = { id: card.card, name: card.name, heir: { id: base.cards[2]!.card, name: base.cards[2]!.name } };
const day = { ...base.days[0]!, active: "m", running: null, job: null, rule_on: null };

const up = (shape: string): Promise<Page> => page(["first_day"], (server) => {
  Object.assign(window, { matchMedia: (q: string) => ({ matches: q === shape, addEventListener: () => undefined }) });
  const got = payload<Wire["Shown"]>("first_day");
  server.open = () => Promise.resolve({ ...got, view: { ...got.view, questions: [], days: [day], mixes: [{ mix: "m", name: "Main", parts, retired }],
    cards: got.view.cards.map((c, i) => ({ ...c, glows: i === 0 })) } });
});

/** What the stylesheet puts out while a note is up. */
const hidden = readFileSync("src/reset/css/talk.css", "utf8").split("\n")
  .flatMap((l) => /^body:has\(\.noted\) (.*)::after \{ display: none; \}/.exec(l)?.slice(1) ?? []);
// a wide page's head and its list's row, and a phone's foot and its list's row
for (const [shape, at] of [[RAIL, [".th-head .th-edit", ".th-head .tq-side"]], [UPRIGHT, [".th-foot .th-mix", ".th-foot .tq-side"]]] as const) {
  const p = await up(shape);
  // fake-dom has no :not(.class), and the strip's light is no part of this
  const out = new Set<FakeEl>(hidden.flatMap((s) => p.root.querySelectorAll(s.replace(":not(.strip)", ""))));
  const edits = at.map((a) => p.root.querySelector(a)!);
  assert.deepEqual(edits.map((n) => n.classList.contains("glow")), [true, true], shape);
  assert.deepEqual(edits.filter((n) => out.has(n)).map((n) => n.className), [], `a note puts Edit's light out at ${shape}`);
  const next = p.root.querySelectorAll(".work-card.glow");
  assert.ok(next.length === 1 && out.has(next[0]!), "the next tap's card keeps a light of its own beside the note's");
}
