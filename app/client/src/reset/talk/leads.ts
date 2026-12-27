// Where a link in what the game says leads, for everything that shows one: a line, a note, the coming home (SC2, SC48, SC54).
import type { Wire } from "../../api/reset";
import { el, tapFeedback } from "../../ui/dom";
import { wide } from "../frame/scroll";
import { TOWN } from "../places/town";
import { partOpen, storesShown, townOpen } from "../shell/parts";
import type { ScreenContext, View, Where } from "../shell/screen";

type Link = Wire["Link"];
/** What `links` and `leads` both say: which thing, of which kind. */
type To = Wire["Beside"] & { words?: string };
type Go = () => void;

/** Where this person is. Null: away from every place with a page, or nobody the player has met. */
export function whereIs(view: View, person: string): Where | null {
  const at = view.people.find((p) => p.person === person)?.at_place ?? null;
  return at && placeAt(view, at.id);
}

function placeAt(view: View, id: string): Where | null {
  return view.places.some((p) => p.place === id) ? { page: "place", id } : null;
}

/** What decides which of these are to tap, and where each goes: a part that says the same need not be drawn again. */
export function ledTo(view: View, links: readonly Link[]): unknown[] {
  return links.map((l) => [l, l.to !== "question" ? pageOf(view, l) : [view.questions.some((q) => q.question === l.id), changedAt(view, l.id)]]);
}

/** Where a card is shown: on the work page, or at the place it stands at. */
function cardAt(view: View, id: string): Where | null {
  const card = view.cards.find((c) => c.card === id);
  if (!card) return null;
  return card.group !== null ? { page: "card", id } : card.at_place && placeAt(view, card.at_place.id);
}

export function pageOf(view: View, link: To): Where | null {
  switch (link.to) {
    case "place": return placeAt(view, link.id);
    case "card": return cardAt(view, link.id);
    case "person": return whereIs(view, link.id);
    case "road": return view.roads.some((r) => r.road === link.id) ? { page: "road", id: link.id } : null;
    case "store": return storesShown(view).some((s) => s.store === link.id) ? { page: "store", id: link.id } : null;
    case "skill": return view.skills.some((s) => s.skill === link.id) && view.screens.some((s) => s.screen === "town") ? { page: "skill", id: link.id } : null;
    default: return null;   // the pages of the Book and the rest aren't built
  }
}

/** An answer that can still be changed is where its row stands (SC85). Somebody with a page in the Book has it there. */
function changedAt(view: View, question: string): Where | null {
  const c = view.changeable.find((x) => x.question === question);
  if (!c) return null;
  const { to, id } = c.beside;
  return to === "person" && partOpen(view, "book") && view.book.person_ids.includes(id) ? { page: "book", id } : pageOf(view, c.beside);
}

function nameOf(view: View, { to, id }: Wire["Beside"]): string | undefined {
  switch (to) {
    case "store": return view.stores.find((s) => s.store === id)?.name;
    case "card": return view.cards.find((c) => c.card === id)?.name;
    case "place": return view.places.find((p) => p.place === id)?.name;
    case "person": return view.people.find((p) => p.person === id)?.name;
    default: return undefined;
  }
}

/** Where the row of an answer that can still be changed stands, and the name of what it stands on (SC85). Somebody's is on Town. */
export function standsAt(view: View, question: string): { name: string; where: Where } | null {
  const on = view.changeable.find((c) => c.question === question)?.beside;
  if (!on) return null;
  const name = nameOf(view, on);
  const where: Where | null = on.to === "person" && townOpen(view) ? { page: "place", id: TOWN } : pageOf(view, on);
  return name !== undefined && where ? { name, where: { ...where, answer: { question, on } } } : null;
}

/** Whether a link goes to one of the home screen's tabs rather than to a page over this one. The town's page is the Town tab. */
export const onATab = (to: Where): boolean => ["card", "next", "skill", "rules", "book", "day"].includes(to.page) || (to.page === "store" && wide()) || (to.page === "place" && to.id === TOWN);

/** Opens what holds an answer's row on the page that a link has come to, and brings the row into sight (SC85). A store's row and a
 * person's sheet are open by then. */
export function showAnswer(root: HTMLElement, { question, on }: NonNullable<Where["answer"]>): void {
  if (on.to === "card") root.querySelector<HTMLButtonElement>(`button.card-more[data-card="${on.id}"]`)?.click();
  const rows = Array.from(root.querySelectorAll<HTMLElement>(`.changeable.can-change[data-question="${question}"]`));
  (rows.find((r) => r.closest("dialog[open]")) ?? rows.find((r) => r.offsetParent !== null))?.scrollIntoView({ block: "nearest" });
}

/** Null: what it names isn't on any page there is. */
export function leads(ctx: ScreenContext, view: View, link: To): Go | null {
  if (link.to === "tab") {
    const tab = view.screens.find((s) => s.screen === link.id)?.screen;
    return tab ? () => { ctx.toTab(tab); } : null;
  }
  if (link.to === "question" && view.questions.some((q) => q.question === link.id)) return () => { ctx.asking.open(link.id); };
  const to = link.to === "question" ? changedAt(view, link.id) : pageOf(view, link);
  return to && (() => { ctx.goTo(to); });
}

/** Every name on the page that leads somewhere is made here. `here`: the place whose page it is written on, which it doesn't lead to. */
export function way(go: Go, words: string, went: (go: Go) => void): HTMLButtonElement {
  const node = el("button", "way", words);
  node.type = "button";
  node.addEventListener("click", () => { tapFeedback(); went(go); });
  return node;
}

function onIt(view: View, link: Link, here: string | null): boolean {
  const to = here === null ? null : pageOf(view, link);
  return to?.page === "place" && to.id === here;
}

/** A named thing as something to tap, or as plain words where it has no page. */
export function named(ctx: ScreenContext, view: View, to: Link["to"], id: string, words: string, here: string | null = null): Node | string {
  const link = { to, id, words }, go = onIt(view, link, here) ? null : leads(ctx, view, link);
  return go ? way(go, words, (g) => { g(); }) : words;
}

/** Written paragraphs, each name in them to tap. One that none of them spells out is after the last. */
export function prose(ctx: ScreenContext, view: View, texts: readonly string[], links: readonly Link[], here: string | null = null): HTMLElement[] {
  let left = links.filter((l) => !onIt(view, l, here));
  return texts.map((text, i) => {
    const mine = left.filter((l) => i === texts.length - 1 || text.includes(l.words));
    left = left.filter((l) => !mine.includes(l));
    const p = el("p");
    p.append(...linked(ctx, view, text, mine));
    return p;
  });
}

/** The text with each link in it to tap, in place. A link whose words aren't there is a button after them. */
export function linked(ctx: ScreenContext, view: View, text: string, links: readonly Link[], went: (go: Go) => void = (go) => { go(); }): (Node | string)[] {
  const out: (Node | string)[] = [], after: (Node | string)[] = [];
  let rest = text;
  const found = links.map((l) => ({ l, go: leads(ctx, view, l), at: text.indexOf(l.words) })).sort((a, b) => a.at - b.at);
  for (const { l, go, at } of found) {
    if (!go) continue;
    const node = way(go, l.words, went);
    const cut = at < 0 ? -1 : rest.indexOf(l.words);
    if (cut < 0) { after.push(" ", node); continue; }
    out.push(rest.slice(0, cut), node);
    rest = rest.slice(cut + l.words.length);
  }
  return [...out, rest, ...after];
}
