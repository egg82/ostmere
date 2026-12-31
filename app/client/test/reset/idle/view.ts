// The hard place's town with somebody idle (SC72): one person with a day of their own, and the player, on a mix whose first job's store is full.
import type { Wire } from "../../../src/api/reset";
import { changed, page, payload, wait, type Page } from "../page";

const hard = payload<Wire["Shown"]>("place/hard").view;
export const who = hard.days.slice(1).find((d) => d.kind === "person")!.owner;
export const name = hard.people.find((p) => p.person === who)!.name;
export const word = (id: string): string => hard.own_words.find((w) => w.word === id)!.text;

type Block = Wire["Block"];
export interface Idle { them: boolean; me: boolean; blocked?: Partial<Block> | undefined; cannot?: string[] }

const idled = (v: Wire["View"], idle: Idle): Wire["View"] => ({
  ...v,
  people: v.people.map((p) => (p.person === who ? { ...p, stands_idle: idle.them, card: null, doing: `${p.name} is idle` } : p)),
  days: v.days.map((d, i) => ({ ...d, stands_idle: i === 0 ? idle.me : d.owner === who && idle.them, cannot: idle.cannot ?? [], line_waits: idle.blocked ? [{ card: "c00", blocked: { reason: null, unmet: [], halves: [], short: [], waits_for: [], unfelt: null, ...idle.blocked } }] : d.line_waits })),
  cards: v.cards.map((c) => (c.card === "c00" ? { ...c, no_room: true } : c)),
});

const first = hard.cards.find((c) => c.card === "c00")!;
/** What is said of them: the first job in the mix, and why it can't run. */
export const said = `${first.name}: ${word("full")}`;
export const unfelt = `${first.name}: ${word("rule_not").replace("{what}", "tired")}`;
export const cant = word("does_not").replace("{jobs}", first.name);
export const lacks = `${first.name}: ${word("rule_lacks").replace("{item}", "roots")}`;

export async function town(idle: Idle, tab = "town", phone = false): Promise<Page> {
  const p = await page(["place/hard"], (s) => { const { open } = s; if (phone) Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => {} }) }); s.open = async () => changed(await open.call(s), (v) => idled(v, idle)); });
  p.root.querySelector(`.tab[data-tab="${tab}"]`)!.click();
  await wait(5);
  return p;
}
