// An emptied mix that nothing names is dropped once it is not open in the editor and has no draft with a job in it (803, 808). The
// server says which those are, and drops no other. A draft with no job goes with its mix.
import type { ScreenContext, View } from "../shell/screen";
import type { Drafts } from "./drafts";

/** For a view that arrives, and for the one that the page stands on as the editor closes. */
export function spareDrop(ctx: ScreenContext, drafts: Drafts): (view: View) => void {
  let busy = false;
  return (view) => {
    const mix = view.spare_mixes.find((m) => drafts.work(m).length === 0);
    if (busy || mix === undefined) return;
    busy = true;
    const done = (): void => { busy = false; };
    ctx.actions.act({ kind: "drop_mix", mix }, true).then((refused) => {
      if (!refused) drafts.drop(mix);
      done();
    }, done);
  };
}
