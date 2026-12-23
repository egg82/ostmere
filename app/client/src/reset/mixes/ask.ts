// What the page asks before it goes on: a new mix's name, or whether a mix is really to be deleted.
import { el, setText } from "../../ui/dom";
import { listed } from "../shell/amounts";
import { noAnswer } from "../shell/refusal";
import type { ScreenContext } from "../shell/screen";

export type Asking = { kind: "name"; given: string } | { kind: "delete"; mix: string; ruled: boolean; users: string[] };
export interface Sheet {
  readonly node: HTMLElement;
  /** `unanswered`: what was asked for got no answer. `refused`: why it wasn't done, or nothing. */
  draw(asking: Asking | null, mix: string, unanswered: boolean, refused: string): void;
}

export function askSheet(ctx: ScreenContext, on: { yes(name: string): void; no(): void }): Sheet {
  const node = el("form", "mix-ask");
  const title = el("p", "ask-title");
  const users = el("p", "ask-users");
  const field = el("label", "ask-field");
  const label = el("span");
  const input = el("input", "ask-name");
  const said = el("p", "refused");
  const yes = el("button", "main-button");
  const no = el("button", "quiet-button");
  let shown: Asking["kind"] | null = null;
  input.type = "text";
  input.autocomplete = "off";
  yes.type = "submit";
  no.type = "button";
  said.setAttribute("role", "status");
  field.append(label, input);
  node.append(title, users, field, said, yes, no);
  const ready = (): void => { yes.disabled = shown === "name" && input.value.trim() === ""; };
  input.addEventListener("input", ready);
  no.addEventListener("click", on.no);
  node.addEventListener("submit", (e) => { e.preventDefault(); if (!yes.disabled) on.yes(input.value.trim()); });

  return {
    node,
    draw: (asking, mix, unanswered, refused) => {
      const opening = shown !== (asking?.kind ?? null);
      shown = asking?.kind ?? null;
      node.hidden = asking === null;
      if (!asking) return;
      if (opening) input.value = asking.kind === "name" ? asking.given : "";
      const naming = asking.kind === "name";
      field.hidden = !naming;
      title.hidden = naming;
      setText(label, ctx.word("heading/name_mix"));
      if (!naming) setText(title, ctx.word(asking.ruled ? "delete_mix_ruled" : "delete_mix_sure", { mix }));
      users.hidden = naming || asking.users.length === 0;
      if (!naming) setText(users, ctx.word("mix_users", { people: listed(asking.users) }));
      setText(yes, ctx.word(naming ? "save" : "delete_yes"));
      setText(no, ctx.word(naming ? "back" : "delete_no"));
      setText(said, refused);
      if (unanswered) noAnswer(ctx, said, yes);
      said.hidden = said.textContent === "";
      ready();
      if (opening) (naming ? input : no).focus();
    },
  };
}
