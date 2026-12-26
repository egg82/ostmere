// After a Save with nothing in the mix, the day's head on Tasks says idle time in the word the editor has for it (789).
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { page, payload, type Page } from "../../page";

const base = payload<Wire["Shown"]>("first_day").view;
const none = { mix: "m", name: "idle", parts: [], retired: null };
const day = { ...base.days[0]!, active: "m", running: "m", job: null };
const up = (): Promise<Page> => page(["first_day"], (server) => {
  const got = payload<Wire["Shown"]>("first_day");
  server.open = () => Promise.resolve({ ...got, view: { ...got.view, mixes: [none], days: [day], bar: { ...base.bar, claims: [], idle: 10_000, empty: [] },
    cards: got.view.cards.map((c) => ({ ...c, ends: null })) } });
});
const texts = (p: Page, selector: string): string[] => p.root.querySelectorAll(selector).filter((n) => !n.hidden).map((n) => n.textContent);

const p = await up();
assert.deepEqual(texts(p, ".th-head .hands-idle"), ["idle 100%"]);
