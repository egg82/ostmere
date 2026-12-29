// The sheet over the editor: what is rarer than tuning (the name, sharing evenly, saving as new, deleting), and whether a mix is really
// to be deleted.
import { el, setText } from "../../../ui/dom";
import { listed } from "../../shell/amounts";
import { noAnswer } from "../../shell/refusal";
import type { ScreenContext } from "../../shell/screen";
import { sounds } from "../../sound/press";

export type Asking = { kind: "more"; town: boolean; name: string; users: string[]; evenly: boolean; saveNew: boolean; drop: boolean } | { kind: "delete"; mix: string; ruled: boolean; users: string[]; to?: string | undefined };
export interface SheetHooks { rename(name: string): void; evenly(): void; saveNew(name: string): void; drop(): void; yes(): void; no(): void }
export interface Sheet {
  readonly node: HTMLElement;
  /** `unanswered`: what was asked for got no answer. `refused`: why it wasn't done, or nothing. */
  draw(asking: Asking | null, unanswered: boolean, refused: string): void;
}

export function askSheet(ctx: ScreenContext, on: SheetHooks): Sheet {
  const node = el("div", "mt-shade"), form = el("form", "sheet mt-sheet");
  const title = el("p", "ask-title"), users = el("p", "ask-users"), said = el("p", "refused");
  const field = el("label", "ask-field"), label = el("span"), input = el("input", "ask-name");
  const button = (className: string, press: () => void): HTMLButtonElement => {
    const b = el("button", className);
    b.type = "button";
    b.addEventListener("click", press);
    return b;
  };
  // not as the field is left: what takes the focus says whose name it is, this mix's or the copy's
  // only what the player has changed: the name the sheet opened with may be the game's, which is never sent back as theirs
  const typed = (): string => (input.value.trim() === opened ? "" : input.value.trim());
  // emptied, a town mix has the game's name again; a mix keeps the one it has
  const keep = (): void => {
    if (shown !== "more" || input.value.trim() === opened || typed() === "" && !town) return;
    on.rename(typed());
    opened = input.value.trim();
  };
  const close = (): void => { keep(); on.no(); };
  const even = button("quiet-button", () => { keep(); on.evenly(); }), saveNew = button("quiet-button", () => { on.saveNew(typed()); });
  const drop = button("quiet-button", () => { on.drop(); }), yes = button("main-button", () => { on.yes(); }), no = button("quiet-button", close);
  const actions = el("div", "sheet-actions");
  let shown: Asking["kind"] | null = null, opened = "", town = false;
  input.type = "text";
  input.autocomplete = "off";
  input.maxLength = 40;
  form.setAttribute("role", "dialog");
  said.setAttribute("role", "status");
  field.append(label, input);
  actions.append(no, yes);
  form.append(title, field, even, saveNew, drop, users, said, actions);
  node.append(form);
  form.addEventListener("submit", (e) => { e.preventDefault(); keep(); });
  node.addEventListener("click", (e) => { if (e.target === node) close(); });
  node.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.preventDefault(); close(); } });

  return {
    node,
    draw: (asking, unanswered, refused) => {
      const opening = shown !== (asking?.kind ?? null);
      const closing = !asking && shown !== null;
      shown = asking?.kind ?? null;
      node.hidden = asking === null;
      if (closing) node.dispatchEvent(new Event("close"));   // as a dialog says it: what waits for the page comes back (talk/notes.ts)
      if (!asking) return;
      const more = asking.kind === "more";
      field.hidden = !more;
      title.hidden = yes.hidden = more;
      even.hidden = !(more && asking.evenly);
      saveNew.hidden = !(more && asking.saveNew);
      drop.hidden = !(more && asking.drop);
      form.setAttribute("aria-label", ctx.word(more ? "mix_more" : "delete_mix"));
      setText(label, ctx.word("heading/name_mix"));
      if (asking.kind === "more" && opening) { input.value = opened = asking.name; town = asking.town; }
      if (asking.kind === "delete") setText(title, asking.to !== undefined ? ctx.word("delete_town_mix", { mix: asking.mix, to: asking.to }) : ctx.word(asking.ruled ? "delete_mix_ruled" : "delete_mix_sure", { mix: asking.mix }));
      users.hidden = asking.users.length === 0;
      setText(users, ctx.word("mix_users", { people: listed(asking.users) }));
      setText(even, ctx.word("share_evenly"));
      setText(saveNew, ctx.word("save_new"));
      setText(drop, ctx.word("delete_mix"));
      setText(yes, ctx.word("delete_yes"));
      setText(no, ctx.word(more ? "close" : "delete_no"));
      sounds(no, more ? "silent" : null);
      setText(said, refused);
      if (unanswered) noAnswer(ctx, said, yes);
      said.hidden = said.textContent === "";
      if (opening) no.focus();
    },
  };
}
