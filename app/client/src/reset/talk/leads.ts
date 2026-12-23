// Where a link in what the game says leads, for everything that shows one: a line, a note, the coming home (SC2, SC48, SC54).
import type { Wire } from "../../api/reset";
import { el, tapFeedback } from "../../ui/dom";
import type { ScreenContext, View, Where } from "../shell/screen";

type Link = Wire["Link"];
type Go = () => void;

/** Where this person is. Null: away from every place with a page, or nobody the player has met. */
export function whereIs(view: View, person: string): Where | null {
  const at = view.people.find((p) => p.person === person)?.at_place ?? null;
  return at && placeAt(view, at.id);
}

function placeAt(view: View, id: string): Where | null {
  return view.places.some((p) => p.place === id) ? { page: "place", id } : null;
}

/** Where a card is shown: on the work page, or at the place it stands at. */
function cardAt(view: View, id: string): Where | null {
  const card = view.cards.find((c) => c.card === id);
  if (!card) return null;
  return card.group === null ? placeAt(view, card.at_place.id) : { page: "card", id };
}

export function pageOf(view: View, link: Link): Where | null {
  switch (link.to) {
    case "place": return placeAt(view, link.id);
    case "card": return cardAt(view, link.id);
    case "person": return whereIs(view, link.id);
    case "store": return view.stores.some((s) => s.store === link.id) ? { page: "store", id: link.id } : null;
    default: return null;   // the pages of a road, the Book and the rest aren't built
  }
}

/** Null: what it names isn't on any page there is. */
export function leads(ctx: ScreenContext, view: View, link: Link): Go | null {
  if (link.to === "question") return view.questions.some((q) => q.question === link.id) ? () => { ctx.asking.open(link.id); } : null;
  const to = pageOf(view, link);
  return to && (() => { ctx.goTo(to); });
}

/** The text with each link in it to tap, in place. A link whose words aren't there is a button after them. */
export function linked(ctx: ScreenContext, view: View, text: string, links: readonly Link[], went: (go: Go) => void = (go) => { go(); }): (Node | string)[] {
  const out: (Node | string)[] = [], after: (Node | string)[] = [];
  let rest = text;
  const found = links.map((l) => ({ l, go: leads(ctx, view, l), at: text.indexOf(l.words) })).sort((a, b) => a.at - b.at);
  for (const { l, go, at } of found) {
    if (!go) continue;
    const node = el("button", "way", l.words);
    node.type = "button";
    node.addEventListener("click", () => { tapFeedback(); went(go); });
    const cut = at < 0 ? -1 : rest.indexOf(l.words);
    if (cut < 0) { after.push(" ", node); continue; }
    out.push(rest.slice(0, cut), node);
    rest = rest.slice(cut + l.words.length);
  }
  return [...out, rest, ...after];
}
