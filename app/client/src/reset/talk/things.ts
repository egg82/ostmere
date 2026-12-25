// Each lesson's thing on the page (SC53): where each kind is, and whether there is one to stand beside at all.
import type { Wire } from "../../api/reset";
import { rulesOpen } from "../mixes/rules/ruleset";
import { partOpen } from "../shell/parts";
import type { View } from "../shell/screen";
import { inSight, rectOf, seenScreen } from "./room";

type Note = Wire["Note"];
type Beside = NonNullable<Note["beside"]>["to"];
export type Used = Exclude<Beside, "question">;

/** What a tap opens, by where on the page it lands. The first that fits is the one. */
export const TAPPED: readonly (readonly [string, Used, (n: HTMLElement) => string])[] = [
  ['.tab[data-tab="rules"]', "part", () => "rules"],
  ['[data-part="settings"]', "part", () => "settings"],
  [".rule-two", "part", () => "rule_mark"],
  [".store-row", "store", (n) => n.dataset["store"]!],
  [".skill-row", "skill", (n) => n.dataset["skill"]!],
  ["[data-card]", "card", (n) => n.dataset["card"]!],
];

/** Where each kind of thing is in the page. */
const THING: Readonly<Partial<Record<Beside, (id: string) => string>>> = {
  card: (id) => `[data-card="${id}"]`,
  store: (id) => `.store-row[data-store="${id}"], .head-tiles`,   // the tiles stand for the stores while those are folded away
  skill: (id) => `.skill-row[data-skill="${id}"]`,
  question: (id) => `[data-question="${id}"]`,
  part: (id) => ({ mix: ".to-day", rules: '.tab[data-tab="rules"]', coming: ".coming-line", rule_mark: ".rule-row.open .rule-two" })[id] ?? `[data-part="${id}"]`,
};

/** The note's thing, where it is in sight. A note about nothing that is on a page stands on the home screen. */
export function thingOf(view: View, n: Note): HTMLElement | null {
  if (n.beside?.to === "part" && n.beside.id === "coming" && view.coming === null) return null;   // it speaks of a time
  const loose = !hasPage(view, n);
  const where = loose ? ".home-notes" : THING[n.beside!.to]!(n.beside!.id);
  const screen = seenScreen();
  for (const node of document.querySelectorAll<HTMLElement>(where)) {
    if (node.closest("[hidden], [inert]")) continue;
    const r = rectOf(node);
    if (r.width > 0 && (loose || r.height > 0) && inSight(node, screen)) return node;
  }
  return null;
}

function hasPage(view: View, { beside }: Note): boolean {
  switch (beside?.to) {
    case "card": return view.cards.some((c) => c.card === beside.id && c.group !== null);
    case "store": return partOpen(view, "ledger") && view.stores.some((s) => s.store === beside.id);
    case "question": return view.questions.some((q) => q.question === beside.id);
    case "skill": return view.skills.some((s) => s.skill === beside.id);
    case "part": return PARTS[beside.id]?.(view) === true;
    default: return false;
  }
}

/** Whether each part of a screen that a note can stand beside is on one. */
const PARTS: Readonly<Record<string, (view: View) => boolean>> = {
  mix: (view) => view.days.length > 0 && partOpen(view, "mix"),
  rules: rulesOpen,
  coming: () => true,   // head.ts draws it beside a time alone, and it waits for one: it is never loose
  settings: () => true,   // "More", or its cell at the rail's foot
  rule_mark: () => true,   // it waits for a rule on a store to be open, and is never loose
};
