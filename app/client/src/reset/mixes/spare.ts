// An emptied mix that nothing names is dropped once it is neither open in the editor nor in draft (803). The server says which those
// are, and drops no other.
import type { ScreenContext, View } from "../shell/screen";
import type { Drafts } from "./drafts";

/** For a view that arrives, and for the one that the page stands on as the editor closes. */
export function spareDrop(ctx: ScreenContext, drafts: Drafts): (view: View) => void {
  let busy = false;
  return (view) => {
    const mix = view.spare_mixes.find((m) => !drafts.has(m));
    if (busy || mix === undefined) return;
    busy = true;
    const done = (): void => { busy = false; };
    ctx.actions.act({ kind: "drop_mix", mix }, true).then(done, done);
  };
}
