// Each lesson's thing on the page (SC53): where each kind is, and whether there is one to stand beside at all.
import type { Wire } from "../../api/reset";
import { phone, wide } from "../frame/scroll";
import { rulesOpen } from "../mixes/rules/ruleset";
import { partOpen } from "../shell/parts";
import type { TabId, View } from "../shell/screen";
import { type Beyond, beyond, inSight, rectOf, seenScreen } from "./room";
import { tasksOf } from "../work/facts";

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
  // where the page is one column the tiles stand for the stores while those are folded away
  store: (id) => `.store-row[data-store="${id}"]${wide() ? "" : ", .head-tiles"}`,
  skill: (id) => `.skill-row[data-skill="${id}"]`,
  question: (id) => `[data-question="${id}"]`,
  part: (id) => ({ mix: ".th", rules: '.tab[data-tab="rules"]', coming: ".coming-line", rule_mark: ".rule-row.open .rule-two" })[id] ?? `[data-part="${id}"]`,
};

/** The tab each kind of thing is on, for a note to stand by its mark while another is open. A kind left out is on every tab, or inside
 *  something the player opens, and then its note waits. */
const TAB: Readonly<Partial<Record<Beside, (id: string, view: View) => TabId | null>>> = {
  card: (id, view) => (view.others_jobs.includes(id) ? "town" : "work"),
  skill: () => (wide() ? null : "town"),
  store: () => (wide() ? "stores" : phone() ? "town" : null),
  part: (id) => (id === "mix" ? "work" : null),
};

/** What a note stands by: its thing in sight, its thing past an edge of the screen, or the mark of the tab that has it. */
export interface Found { readonly thing: HTMLElement; readonly at: "here" | Beyond | "tab" }

/** A note about nothing that is on a page stands on the home screen. */
export function thingOf(view: View, n: Note): Found | null {
  if (n.beside?.to === "part" && n.beside.id === "coming" && view.coming === null) return null;   // it speaks of a time
  const loose = !hasPage(view, n);
  const where = loose ? ".home-notes" : THING[n.beside!.to]!(n.beside!.id);
  const screen = seenScreen();
  let off: Found | null = null;
  for (const thing of document.querySelectorAll<HTMLElement>(where)) {
    if (thing.closest("[hidden], [inert]")) continue;
    const r = rectOf(thing);
    if (r.width === 0 || (!loose && r.height === 0)) continue;
    if (inSight(thing, screen)) return { thing, at: "here" };
    const at = loose ? null : beyond(thing, screen);
    if (at) off ??= { thing, at };
  }
  return off ?? (loose ? null : tabOf(view, n));
}

function tabOf(view: View, { beside }: Note): Found | null {
  const tab = TAB[beside!.to]?.(beside!.id, view) ?? null;
  const thing = tab && document.querySelector<HTMLElement>(`.tab[data-tab="${tab}"]`);
  return thing && thing.getAttribute("aria-current") === null && !thing.closest("[hidden], [inert]") && rectOf(thing).width > 0 ? { thing, at: "tab" } : null;
}

function hasPage(view: View, { beside }: Note): boolean {
  switch (beside?.to) {
    case "card": return view.others_jobs.includes(beside.id) || tasksOf(view).cards.some((c) => c.card === beside.id && c.group !== null);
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
