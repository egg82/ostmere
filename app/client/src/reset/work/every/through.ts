// An everyday job whose share comes through a mix inside the running one (SC24): no key can set that, so its card says how much
// comes through which, with a button that opens that mix in the editor at the job's row.
import { el } from "../../../ui/dom";
import { shared } from "../../mixes/facts";
import { keyOf, WHOLE } from "../../mixes/shares";
import { fill } from "../../places/townsrow";
import type { ScreenContext, View } from "../../shell/screen";
import { opens } from "../../sound/press";

/** The mixes with a row for the job: each inside the running one with what comes through it, and the running one where it has one. */
function holding(view: View, card: string): { through: ReadonlyMap<string, number>; own: string | null } {
  const [mine] = view.days;
  const running = mine?.running ?? mine?.active ?? null;
  const through = new Map<string, number>();
  let own: string | null = null;
  const walk = (mix: string, of: number, seen: readonly string[]): void => {
    for (const p of view.mixes.find((m) => m.mix === mix)?.parts ?? []) {
      if (p.kind === "mix" && !seen.includes(p.mix)) walk(p.mix, of * p.share / WHOLE, [...seen, p.mix]);
      else if (p.kind === "card" && p.card === card && p.share > 0) {
        if (mix === running) own = mix;
        else through.set(mix, (through.get(mix) ?? 0) + of * p.share / WHOLE);
      }
    }
  };
  if (running !== null) walk(running, WHOLE, [running]);
  return { through, own };
}

/** `draw` is true where some of the share comes through a mix, and so there are no keys. `card`: null for one that isn't everyday. */
export function throughLines(ctx: ScreenContext): { node: HTMLElement; draw(view: View, card: string | null): boolean } {
  const node = el("div", "card-through");
  let owner = "";

  function change(mix: string, name: string, card: string): HTMLElement {
    const b = el("button", "quiet-button", ctx.word("mix_change", { mix: name }));
    b.type = "button";
    opens(b);
    b.addEventListener("click", () => {
      node.closest("dialog")?.close();
      ctx.goTo({ page: "day", id: owner, mix, part: keyOf({ kind: "card", id: card }),
        back: () => { document.querySelector<HTMLElement>(`.card-more[data-card="${card}"]`)?.click(); } });
    });
    return b;
  }

  return {
    node,
    draw: (view, card) => {
      const { through, own } = card === null ? { through: new Map<string, number>(), own: null } : holding(view, card);
      node.hidden = through.size === 0;
      owner = view.days[0]?.owner ?? "";
      const name = (mix: string): string => view.mixes.find((m) => m.mix === mix)?.name ?? "";
      const said = [...through].map(([mix, share]) => [mix, name(mix), shared(share)] as const);
      const last = through.size > 0 && own !== null ? [own, name(own)] as const : null;
      fill(node, [card, said, last], () => [
        ...said.flatMap(([mix, called, n]) => [el("p", "through-mix", ctx.word("share_through", { n, mix: called })), change(mix, called, card!)]),
        ...(last ? [change(last[0], last[1], card!)] : []),
      ]);
      return through.size > 0;
    },
  };
}
