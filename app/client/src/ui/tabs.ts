// The panel's tabs: one row of buttons, each with its words from the catalog, that tells `select` which tab a tap chose
// and shows which one is on: Tasks, the town (named by ui.town.title, as its heading is), Rules, the Map (ui/map/mappage.ts
// shows it once a place is revealed) and Book. game.css gives the one row three forms: the desktop's left rail
// (docs/design/redesign.md, "Desktop frame"), a row over the cards on a landscape phone, and a phone's bottom bar with an
// icon each (ui/partseat.ts seats it). Book (ui/book/book.ts owns its button) is a view like Town, except on a phone, where
// it opens a sheet and the tab on stays as it was (Screen decides).
import type { Catalog } from "../game/page/catalog";
import { UI } from "../game/page/text";
import { el, tapFeedback } from "./dom";
import { unmark } from "./feedback/fresh";

export type Tab = "cards" | "town" | "rules" | "map" | "book";

export class PanelTabs {
  readonly root = el("nav", "tabs");
  readonly cards = el("button", "tab");
  readonly town = el("button", "tab");
  readonly rules = el("button", "tab");
  readonly map = el("button", "tab");
  /** The tab whose panel shows. */
  on: Tab = "cards";

  constructor(catalog: Catalog, readonly book: HTMLButtonElement, select: (tab: Tab) => void) {
    const tabs = [[this.cards, UI.tabCards, "cards"], [this.town, UI.townTitle, "town"], [this.rules, UI.ordersHeading, "rules"], [this.map, UI.bookMap, "map"]] as const;
    for (const [button, key, tab] of tabs) {
      button.type = "button";
      button.textContent = catalog.text.get(key);
      button.dataset.tab = tab;   // a lesson's mark of the way to a tab
    }
    for (const [button, tab] of [...tabs.map(([b, , t]) => [b, t] as const), [book, "book"] as const]) {
      button.addEventListener("click", () => {
        tapFeedback();
        select(tab);
      });
    }
    this.rules.style.visibility = this.town.style.visibility = this.map.style.visibility = "hidden";
    this.root.append(this.cards, this.town, this.rules, this.map, book);
  }

  /** The tab `on`'s panel shown and its button pressed, the others hidden and not; while the editor is open (`editing`)
   * no panel shows. `root` learns the tab on (game.css: the desktop's Town view takes the middle and the right) and whether an editor has the screen (the Rules tab or `editing`: a phone's scene steps aside). */
  show(editing: boolean, panels: Readonly<Record<Tab, HTMLElement>>, root: HTMLElement): void {
    root.dataset.tab = this.on;
    root.classList.toggle("scene-aside", editing || this.on === "rules");   // an editor has the screen: game.css gives a phone's art room to it
    for (const [button, tab] of [[this.cards, "cards"], [this.town, "town"], [this.rules, "rules"], [this.map, "map"], [this.book, "book"]] as const) {
      const panel = panels[tab];
      panel.hidden = editing || this.on !== tab;
      if (!panel.hidden) unmark(button);   // something that arrived while another tab was open dotted this one (screen.ts)
      button.classList.toggle("on", this.on === tab);
      button.setAttribute("aria-pressed", String(this.on === tab));
    }
  }
}
