// What the old journal's page asks to be marked with (docs/design/journal.md, "Marks on the page"; contract/town/journal.txt,
// "JOURNAL"): a page's wear and its days' event marks. marks/place.ts draws and places them.
import type { JournalDay } from "../../api/types";
import type { Wanted } from "../../marks/place";
import { seeded } from "../ledger/fights";
import type { Page } from "./journal";

/** The most event marks one page carries, besides its wear. */
export const PAGE_EVENT_MARKS = 2;

/** What `page` asks for: one wear mark, now and then two, keyed by the save and the page, then the marks of the days on
 * it, in day order, at most PAGE_EVENT_MARKS, each keyed by the save, its day and its kind. */
export function wantedOf(saveId: number, page: Page, days: readonly JournalDay[]): Wanted[] {
  const at = `marks|${saveId}|${page.id}`;
  const wear = seeded(`${at}|wear`)() < 0.7 ? 1 : 2;
  const wanted: Wanted[] = Array.from({ length: wear }, (_, i) => ({ kind: "wear", key: `${at}|wear|${i}` }));
  const onPage = new Set(page.notes.map((n) => n.day));
  const events = days.filter((d) => onPage.has(d.day))
    .flatMap((d) => d.marks.map((kind): Wanted => ({ kind, key: `marks|${saveId}|${d.day}|${kind}` })));
  return [...wanted, ...events.slice(0, PAGE_EVENT_MARKS)];
}
