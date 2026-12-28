// Whether Next is there to open, and from when it stands on the page. Next holds jobs (SC84): a mix in an older save's runs out.
import type { View } from "../shell/screen";

/** Nothing in Next's list: there is nothing to open. */
export const bareNext = (view: View): boolean => view.queued.length === 0;
/** From when anything can wait (SC75): Next's line on a wide page, its row among the rules and the phone's button stand by this. */
export const nextStands = (view: View): boolean => !bareNext(view) || view.cards.some((c) => c.queue_as !== null);
