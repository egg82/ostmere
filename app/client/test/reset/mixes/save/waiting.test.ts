// An emptied mix that has a draft with a job in it is in the head's list with the mark of a draft, and a press on it there opens the
// draft in the editor without putting the mix to work. Save makes it an ordinary mix, and with the draft undone it is spare (803, 808).
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import type { FakeEl } from "../../../fake-dom";
import { changed, page, payload, wait, type Page } from "../../page";
import { all, one, press, rows, save, undo } from "../editor/helpers";

const base = payload<Wire["Shown"]>("first_day").view;
const card = base.cards.find((c) => c.mixable)!.card;
const job = { kind: "card" as const, card, share: 1000, name: card, finished: false };
const main = { mix: "m", name: "Main", parts: [{ ...job, share: 5000 }], retired: null };
const emptied = { mix: "e", name: "Emptied", parts: [], retired: null };
const day = { ...base.days[0]!, active: "m", running: "m", job: null };
const kept = new Map<string, string>();
const storage = { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => { kept.set(k, v); } };

/** `now`: what the draft of the emptied mix has; null is no draft. The server keeps what is saved. */
const up = (now: Wire["Part"][] | null, change: (v: Wire["View"]) => Wire["View"] = (v) => v): Promise<Page> => page(["first_day"], (server) => {
  kept.set("ostmere.mix-drafts", JSON.stringify(now ? [["e", { from: [], steps: [[]], now, owner: day.owner }]] : []));
  Object.assign(window, { localStorage: storage });
  let got = changed(payload<Wire["Shown"]>("first_day"), (v) => change({ ...v, mixes: [main, emptied], days: [day] }));
  server.open = () => Promise.resolve(got);
  server.act = (asked) => {
    server.asked.push(asked);
    const a = asked.action;
    if (a.kind === "save_mix") got = changed(got, (v) => ({ ...v, mixes: v.mixes.map((m) => (m.mix === a.mix ? { ...m, parts: [job] } : m)) }));
    return Promise.resolve(got);
  };
});
const listed = (p: Page): FakeEl[] => all(p, ".th-head .tq-row");
const row = (p: Page): FakeEl | undefined => listed(p).find((r) => r.querySelector(".tq-name")!.textContent === "Emptied");
const note = (p: Page): string => row(p)!.querySelector(".tq-note")!.textContent;
const sent = (p: Page): string[] => p.server.asked.map((a) => a.action.kind);
const tap = async (p: Page): Promise<void> => { press(one(p, ".th-head .th-mix")); press(row(p)!.querySelector(".tq-pick")!); await wait(10); };

// listed only while its draft has a job in it
assert.equal(row(await up(null)), undefined);
assert.equal(row(await up([])), undefined);
// and only on a row that may take that job
assert.equal(row(await up([job], (v) => ({ ...v, cards: v.cards.map((c) => (c.card === card ? { ...c, crews_job: true } : c)) }))), undefined);
let p = await up([job]);
assert.equal(note(p), "Unsaved changes");

// a press opens the draft and puts nothing to work
await tap(p);
assert.equal(rows(p).length, 1);
assert.ok(!sent(p).includes("run_mix"), sent(p).join());

// saved, it is a mix like any other
press(save(p));
await wait(10);
assert.deepEqual(sent(p).filter((k) => k !== "preview"), ["save_mix"]);
press(one(p, ".mix-head .head-sign"));
await wait(10);
assert.equal(note(p), "");
await tap(p);
assert.deepEqual(sent(p).filter((k) => k !== "preview"), ["save_mix", "run_mix"]);

// with the draft undone it is empty again, and goes where the server calls it spare
p = await up([job]);
await tap(p);
undo(p);
p.held.take({ kind: "view", view: { ...p.held.view!, spare_mixes: ["e"] } });
press(one(p, ".mix-head .head-sign"));
await wait(10);
assert.deepEqual(sent(p).filter((k) => k !== "preview"), ["drop_mix"]);
assert.equal(row(p), undefined);
