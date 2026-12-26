// Parties' order and a card's settings while the page hasn't been told an answer (a finger is down, work/press.ts): the second tap
// is made on that answer, so it isn't refused as stale and dropped. The server here refuses a count that isn't its own.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { openSheetOf, page, payload, pickerAt, wait, type Page } from "../page";

type View = Wire["View"];
type Body = Parameters<Page["server"]["act"]>[0];

/** A server that keeps what it is sent. */
async function start(first: View, id: string, apply: (view: View, action: Body["action"]) => View) {
  let now = first;
  const p = await page([], (s) => {
    s.open = () => Promise.resolve({ kind: "view", view: now });
    s.act = (request) => {
      s.asked.push(request);
      if (request.after !== now.actions) return Promise.resolve({ kind: "refused", why: "stale", blocked: null, cannot_go: [], view: now });
      now = { ...apply(now, request.action), actions: now.actions + 1 };
      return Promise.resolve({ kind: "view", view: now });
    };
  });
  p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === id)!.click();
  await wait();
  p.held.tellWhen = () => undefined;
  return { p, view: (): View => now };
}

const board = payload<Wire["Shown"]>("sending/board").view;
const ordered: View = { ...board, party_order: [{ who: "hand", twice: false, me: "never", only_card: null }],
  cards: board.cards.map((c) => (c.card === "c21" ? { ...c, one_place: true, every_job: true } : c)) };
const o = await start(ordered, "c21", (view, action) => {
  assert.ok(action.kind === "set_order");
  return { ...view, party_order: action.picks.map(({ card, ...rest }) => ({ ...rest, only_card: card === null ? null : { id: card, name: card } as View["party_order"][number]["only_card"] })) };
});
const pick = async (part: string, value: string): Promise<void> => {
  const { button, options } = pickerAt(o.p, `.order-${part}`);
  button.click();
  options.find((x) => x.getAttribute("data-value") === value)!.click();
  await wait(10);
};
await pick("who", "rested");
await pick("twice", "on");
assert.deepEqual(o.view().party_order.map((r) => [r.who, r.twice]), [["rested", true]], "both are in");

const settings = payload<Wire["Shown"]>("sending/settings").view;
const s = await start(settings, "c27", (view, action) => {
  assert.ok(action.kind === "change_setting");
  return { ...view, cards: view.cards.map((c) => (c.card === action.card ? { ...c, settings: c.settings.map((x) => (x.setting === action.setting ? { ...x, option: action.option } : x)) } : c)) };
});
const choices = (): FakeEl[] => openSheetOf(s.p).querySelector(".settings")!.querySelector(".choices")!.querySelectorAll(".choice");
const chosen = (): string => s.view().cards.find((c) => c.card === "c27")!.settings.find((x) => x.setting === "v1")!.option;
const was = chosen();
const at = choices().findIndex((b) => b.dataset["option"] === was);
const other = choices()[at === 0 ? 1 : 0]!;
other.click();
await wait(10);
assert.equal(chosen(), other.dataset["option"]);
choices()[at]!.click();
await wait(10);
assert.equal(chosen(), was, "back again, on a page that still shows the first");
