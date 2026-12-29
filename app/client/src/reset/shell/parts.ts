// The parts of the page that open one by one in the opening (View.opened; null once it is over). As on today's page, `mix` is in too once there is
// a mix or a rule, `ledger` brings the stores, and `book` the Book.
import type { Store } from "../head/rates";
import { lengthen, scrollPageBy, wide } from "../frame/scroll";
import { heldAt } from "./amounts";
import type { View } from "./screen";

const PARTS = ["mix", "ledger", "book", "camp"] as const;
type Part = (typeof PARTS)[number];

export function partOpen(view: View, part: Part): boolean {
  if (part === "camp") return view.camp !== null;   // the server says when
  if (view.opened === null || view.opened.open_parts.includes(part)) return true;
  return part === "mix" && (view.mixes.length > 0 || view.orders.length > 0);
}

/** Whether the Book has its parts yet. */
export const bookOpen = (view: View): boolean => view.screens.some((s) => s.screen === "book") && partOpen(view, "book");

/** Whether Town's page, as the window is now, has more on it than its title (SC3): somebody other than the player, who isn't among the
 * people. One column has its picture there too, and keeps the tab the player has opened; a wide page has the picture beside it. */
export const townOpen = (view: View): boolean => view.opened === null || view.people.length > 0 || (!wide() && (view.picture !== null || view.screens.some((s) => s.screen === "town" && !s.new)));

/** Hours, places and carts have an amount and no rate. What is left of them stands on what asks for it, and they are no store. */
export const realStores = (view: View): Store[] => view.stores.filter((s) => s.rated);

/** The stores that have a page. */
/** Those that a list of stores has: a find with none left isn't there (SC46). */
export const storesListed = (view: View): Store[] => realStores(view).filter((s) => !s.find || s.now !== null && heldAt(s.now, view.at) > 0);
export const storesShown = (view: View): Store[] => (partOpen(view, "ledger") ? storesListed(view) : []);

/** What is on screen under `screen`, below `top`, is where it was once the call that this answers is made, if a part opened in between. */
export function keepReading(was: View | null, view: View, screen: HTMLElement, top: number): () => void {
  if (!was || PARTS.every((p) => partOpen(was, p) || !partOpen(view, p))) return () => undefined;
  const seen = Array.from(screen.querySelectorAll<HTMLElement>("*"), (node) => ({ node, at: node.getBoundingClientRect() }))
    .filter((s) => s.node.children.length === 0 && s.at.height > 0 && s.at.top >= top);
  return () => {
    const still = seen.find((s) => screen.contains(s.node) && s.node.getBoundingClientRect().height > 0);
    if (!still) return;
    const off = (): number => still.node.getBoundingClientRect().top - still.at.top;
    if (off() !== 0) scrollPageBy(off());
    const short = off();
    if (short <= 0) return;
    lengthen(screen, short);
    scrollPageBy(short);
  };
}
