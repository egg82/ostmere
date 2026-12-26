// Every list that the player puts in order has one handle at the left of its rows (SC23): Next, the rules and a mix's jobs. A drag, the
// two buttons and the arrow keys move a row; one that can't be moved has none; a list that changes under a drag moves no other row.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { UPRIGHT } from "../../../src/ui/layout";
import { FakeEvent, pointer, type FakeEl } from "../../fake-dom";
import { changed, page, payload, wait } from "../page";
import { press as tapOn, rows as ruleRows, rulesPage, withRules } from "../mixes/rules";

const handleOf = (row: FakeEl): FakeEl | null => row.querySelector(".rule-handle");
const shown = (row: FakeEl): boolean => { const h = handleOf(row); return h !== null && !h.hidden; };
const menuOf = (row: FakeEl): FakeEl[] => row.querySelectorAll(".rule-menu button");
const key = (row: FakeEl, k: string): void => { handleOf(row)!.dispatchEvent(new FakeEvent("keydown", { key: k })); };
/** Rows 100px tall, one under another. */
const lay = (all: FakeEl[]): void => { all.forEach((r, i) => { r.rect = { ...r.rect, top: i * 100, bottom: i * 100 + 100 }; }); };
/** Takes the row's handle up and carries it to height `y`; the answer lets go there. */
function carry(row: FakeEl, y: number): () => void {
  const handle = handleOf(row)!;
  handle.dispatchEvent(pointer("pointerdown", 10, 10));
  handle.dispatchEvent(pointer("pointermove", 10, y));
  return () => { handle.dispatchEvent(pointer("pointerup", 10, y)); };
}

// Next
{
  const first = payload<Wire["Shown"]>("thirty_cards").view;
  const tap = (card: string, all_day = false): Wire["View"]["queued"][number] => ({ kind: "tap", card, name: card, until_stages: 1, lacks: [], all_day });
  const p = await page(["thirty_cards"], () => {
    Object.assign(window, { matchMedia: (q: string) => ({ matches: q === UPRIGHT, addEventListener: () => undefined }) });
  });
  const rows = (): FakeEl[] => p.root.querySelectorAll(".tq-queue-list")[0]!.querySelectorAll(".tq-row");
  const names = (): string => rows().map((r) => r.querySelector(".tq-name")!.textContent).join(" ");
  const queued = async (...queue: Wire["View"]["queued"]): Promise<void> => {
    p.held.take(changed({ kind: "view", view: first } as Wire["Shown"], (v) => ({ ...v, queued: queue, queued_on: null })));
    await wait(60);
  };
  const sent = (): string => {
    const a = p.server.asked.at(-1)!.action;
    assert.equal(a.kind, "set_queue");
    return a.kind === "set_queue" ? a.queue.map((e) => (e.kind === "tap" ? e.card : e.kind)).join(" ") : "";
  };

  await queued(tap("day", true), tap("a"), tap("b"), tap("c"));
  assert.deepEqual(rows().map(shown), [false, true, true, true], "the one with the whole day has none");
  assert.ok(rows()[0]!.querySelector(".row-grip"), "and its room stays");
  assert.equal(p.root.querySelectorAll(".tq-place").length, 0, "no numbers of places");
  assert.equal(handleOf(rows()[1]!)!.getAttribute("aria-label"), "Move");

  lay(rows());
  let drop = carry(rows()[3]!, 150);
  assert.ok(rows()[1]!.classList.contains("drop-before"));
  drop();
  await wait(60);
  assert.equal(sent(), "day c a b", "a drag");

  await queued(tap("a"), tap("b"), tap("c"));
  tapOn(handleOf(rows()[1]!)!);
  assert.deepEqual(menuOf(rows()[1]!).map((b) => b.textContent), ["Move up", "Move down"]);
  tapOn(menuOf(rows()[1]!)[0]!);
  await wait(60);
  assert.equal(sent(), "b a c", "Move up");
  await queued(tap("a"), tap("b"), tap("c"));
  tapOn(menuOf(rows()[1]!)[1]!);
  await wait(60);
  assert.equal(sent(), "a c b", "Move down");

  await queued(tap("a"), tap("b"), tap("c"));
  key(rows()[2]!, "ArrowUp");
  await wait(60);
  assert.equal(sent(), "a c b", "the keys");

  // the first entry starts under the finger: the list waits, and the drop moves the row that was taken up
  await queued(tap("a"), tap("b"), tap("c"));
  lay(rows());
  drop = carry(rows()[2]!, 150);
  await queued(tap("b"), tap("c"));
  assert.equal(names(), "a b c", "nothing moves under a drag");
  drop();
  await wait(60);
  assert.equal(sent(), "c b");

  // and when what it was dropped on has gone, or the row itself, nothing is sent
  for (const left of [[tap("a"), tap("c")], [tap("a"), tap("b")]]) {
    await queued(tap("a"), tap("b"), tap("c"));
    lay(rows());
    const asked = p.server.asked.length;
    drop = carry(rows()[2]!, 150);
    await queued(...left);
    drop();
    await wait(60);
    assert.equal(p.server.asked.length, asked);
  }

  await queued(tap("a"));
  assert.deepEqual(rows().map(shown), [false], "alone, there is nowhere to go");
}

// the rules
{
  const season = (value: string): Wire["Day"]["rules"][number] => ({ kind: "mix", when: { kind: "season", season_id: value, name: null }, and_when: null, mix: "mix_1" });
  const otherwise: Wire["Day"]["rules"][number] = { kind: "mix", when: { kind: "otherwise" }, and_when: null, mix: "mix_1" };
  const p = await rulesPage(withRules([season("spring"), season("summer"), season("autumn"), otherwise]));
  const rows = (): FakeEl[] => ruleRows(p);
  const sent = (): string => {
    const a = p.server.asked.at(-1)!.action;
    assert.equal(a.kind, "set_rules");
    return a.kind === "set_rules" ? a.rules.map((r) => (r.when.kind === "season" ? r.when.season_id : r.when.kind)).join(" ") : "";
  };
  assert.deepEqual(rows().map(shown), [true, true, true, false], "otherwise stays last and has none");
  assert.ok(rows()[3]!.querySelector(".row-grip"));
  assert.equal(p.root.querySelectorAll(".queue-up, .queue-down").length, 0, "no buttons in the opened row");

  lay(rows());
  carry(rows()[0]!, 250)();
  await wait(60);
  assert.equal(sent(), "summer autumn spring otherwise", "a drag");

  tapOn(handleOf(rows()[1]!)!);
  tapOn(menuOf(rows()[1]!)[0]!);
  await wait(60);
  assert.equal(sent(), "autumn summer spring otherwise", "Move up");
  assert.ok(menuOf(rows()[0]!)[0]!.disabled, "first, it can't go up");
  tapOn(menuOf(rows()[0]!)[1]!);
  await wait(60);
  assert.equal(sent(), "summer autumn spring otherwise", "Move down");

  key(rows()[2]!, "ArrowUp");
  await wait(60);
  assert.equal(sent(), "summer spring autumn otherwise", "the keys");
  const asked = p.server.asked.length;
  key(rows()[2]!, "ArrowDown");
  await wait(60);
  assert.equal(p.server.asked.length, asked, "never past otherwise");
}

// a mix's jobs: their order says which build is paid first, and reaches the save
{
  const got = structuredClone(payload<Wire["Shown"]>("mixes/small"));
  const [a, b] = got.view.cards.filter((x) => x.most === 0).map((x) => x.card) as [string, string];
  const mix = got.view.mixes.find((m) => m.mix === got.view.days[0]!.active)!;
  mix.parts = [a, b].map((card) => ({ kind: "card" as const, card, share: 4000, name: card, finished: false }));
  const p = await page(["mixes/small", "mixes/small_after"], (server) => { server.open = () => Promise.resolve(got); });
  tapOn(p.root.querySelector(".th-edit")!);
  const rows = (): FakeEl[] => p.root.querySelectorAll("li.mt[data-part]");
  const order = (): string[] => rows().map((r) => r.dataset["part"]!.slice("card:".length));
  assert.deepEqual(rows().map(shown), [true, true]);
  assert.equal(p.root.querySelector(".mt.idle .rule-handle"), null, "idle time has none");

  lay(rows());
  carry(rows()[0]!, 150)();
  assert.deepEqual(order(), [b, a], "a drag");
  handleOf(rows()[1]!)!.dispatchEvent(pointer("pointerdown", 10, 10));   // a touch sends no click after its drag: the next tap is heard
  handleOf(rows()[1]!)!.dispatchEvent(pointer("pointerup", 10, 10));
  tapOn(handleOf(rows()[1]!)!);
  tapOn(menuOf(rows()[1]!)[0]!);
  assert.deepEqual(order(), [a, b], "Move up");
  tapOn(menuOf(rows()[0]!)[1]!);
  assert.deepEqual(order(), [b, a], "Move down");
  key(rows()[1]!, "ArrowUp");
  assert.deepEqual(order(), [a, b], "the keys");

  key(rows()[1]!, "ArrowUp");
  const save = p.root.querySelectorAll("button").find((x) => x.textContent === "Save")!;
  tapOn(save);
  await wait(60);
  const action = p.server.asked.at(-1)!.action;
  assert.equal(action.kind, "save_mix");
  assert.deepEqual(action.kind === "save_mix" && action.parts.map((x) => x.kind === "card" && x.card), [b, a], "saved in its new order");
}
