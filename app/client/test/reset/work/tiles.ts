// The work page on thirty_cards with a test's own cards, for the files here that press a tile.
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { changed, openSheetOf, page, payload, wait, type Page } from "../page";

export type View = Wire["View"];
export type Card = Wire["Card"];
const base = payload<Wire["Shown"]>("thirty_cards").view;
/** A card that a tap starts, short of nothing. */
const plain: Card = {
  ...base.cards[0]!, changes: [], group: "could_start", matters: "nothing", price: [], stages: [], stage: 1, work: 3, one_tap: "start", blocked: null, unmet_need: null,
  queue_as: "tap", progress: null, opens_at: null, ready_at: null, back_at: null, out: [], settings: [], most: 0, least: 0, nobody_on: false, count: null, at_place: null,
};
/** A view of cards x0, x1 and on, after the opening unless `more` says otherwise. */
export const at = (cards: Partial<Card>[], more: Partial<View> = {}): View =>
  ({ ...base, opened: null, days: [], mixes: [], queued: [], queued_on: null, ended: [], notes: [], questions: [], cards: cards.map((c, i) => ({ ...plain, card: `x${i}`, name: `card ${i}`, ...c })), ...more });
export const price = (name: string, need: number, have: number): Card["price"][number] =>
  ({ store: name, name, one: null, need_units: need * 3_600_000, have_units: have * 3_600_000, laid_units: 0, gathering: null });
export const up = (v: View): Promise<Page> => page(["thirty_cards"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), () => v); });
export const send = (p: Page, view: View): void => { p.held.take({ kind: "view", view } as Wire["Shown"]); };
export const row = (p: Page, id: string): FakeEl => p.root.querySelectorAll(".work-card").find((c) => c.querySelector(".card-more")?.dataset["card"] === id)!;
/** Its sheet, open or shut. */
export const sheet = (p: Page, id: string): FakeEl => row(p, id).querySelector(".card-sheet") ?? openSheetOf(p);
export async function tap(p: Page, id: string, on = ".card-tap"): Promise<void> {
  row(p, id).querySelector(on)!.click();
  await wait();
}
