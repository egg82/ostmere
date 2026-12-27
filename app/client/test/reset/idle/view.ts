// The hard place's town with somebody idle (SC72): one person with a day of their own, and the player, on a mix whose first job's store is full.
import type { Wire } from "../../../src/api/reset";
import { changed, page, payload, wait, type Page } from "../page";

const hard = payload<Wire["Shown"]>("place/hard").view;
export const who = hard.days.slice(1).find((d) => d.kind === "person")!.owner;
export const name = hard.people.find((p) => p.person === who)!.name;
export const word = (id: string): string => hard.own_words.find((w) => w.word === id)!.text;

export interface Idle { them: boolean; me: boolean }

const idled = (v: Wire["View"], idle: Idle): Wire["View"] => ({
  ...v,
  people: v.people.map((p) => (p.person === who ? { ...p, stands_idle: idle.them, card: null, doing: `${p.name} is idle` } : p)),
  days: v.days.map((d, i) => ({ ...d, stands_idle: i === 0 ? idle.me : d.owner === who && idle.them })),
  cards: v.cards.map((c) => (c.card === "c00" ? { ...c, no_room: true } : c)),
});

/** Why, as the tile of the first job in the mix says it. */
export const why = word("store_full").replace("{item}", hard.cards.find((c) => c.card === "c00")!.gives.map((g) => g.name).join(", "));

export async function town(idle: Idle, tab = "town", phone = false): Promise<Page> {
  const p = await page(["place/hard"], (s) => { const { open } = s; if (phone) Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => {} }) }); s.open = async () => changed(await open.call(s), (v) => idled(v, idle)); });
  p.root.querySelector(`.tab[data-tab="${tab}"]`)!.click();
  await wait(5);
  return p;
}
