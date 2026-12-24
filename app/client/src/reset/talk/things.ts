// Each lesson's thing on the page (SC53): where each kind is, and whether there is one to stand beside at all.
import type { Wire } from "../../api/reset";
import { canMake } from "../mixes/rules/rulenew";
import { partOpen } from "../shell/parts";
import type { View } from "../shell/screen";
import { inSight, rectOf, seenScreen } from "./room";

type Note = Wire["Note"];
type Beside = NonNullable<Note["beside"]>["to"];

/** Where each kind of thing is in the page. */
const THING: Readonly<Partial<Record<Beside, (id: string) => string>>> = {
  card: (id) => `[data-card="${id}"]`,
  store: (id) => `.store-row[data-store="${id}"], .head-tiles`,   // the tiles stand for the stores while those are folded away
  skill: (id) => `.skill-row[data-skill="${id}"]`,
  question: (id) => `[data-question="${id}"]`,
  part: (id) => ({ mix: ".to-day", rules: ".mix-rules", coming: ".coming-line" })[id] ?? `[data-part="${id}"]`,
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
  rules: (view) => partOpen(view, "mix") && view.days.some((d) => d.rules.length > 0 || canMake(view, d)),
  coming: () => true,   // head.ts draws it beside a time alone, and it waits for one: it is never loose
};
