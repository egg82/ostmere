// What a screen is, and what it is given.
import type { Wire } from "../../api/reset";
import type { More } from "../foot/more/more";
import type { Asking } from "../questions/asking";
import type { Lightings } from "../scene/lightings";
import type { Sight } from "../talk/sight";
import type { Notes } from "../talk/notes";
import type { Last } from "../work/last";
import type { Actions } from "./actions";
import type { Art } from "./art";
import type { Opened } from "./fresh";
import type { Press } from "../work/press";
import type { Trail } from "./trail";
import type { WordId } from "./words";

export type View = Wire["View"];

/** A tab: one of the server's screens, or a wide page's stores (SC46). */
export type TabId = View["screens"][number]["screen"] | "stores";

/** What is told in the picture's column: a scene, or the screen at the end of them. */
export type Column = "scene" | "end";

/** What a link on the page leads to. */
export interface Where {
  readonly page: "card" | "next" | "place" | "road" | "rim" | "store" | "skill" | "rules" | "book" | "day";
  readonly id: string;
  /** Of a card: its sheet opens too. */
  readonly open?: boolean;
  /** Of a store: whose it is. Left out: the first of its name, the town's before an outpost's. */
  readonly at?: string;
  /** Of a day: the mix it opens on, and the row of it that has the keyboard, by its `keyOf`. Of the town's page, `part` is what it comes into view at. */
  readonly mix?: string;
  readonly part?: string;
  /** Of a day's rules: the one that opens, by its place, or the store that a new one waits on. */
  readonly rule?: number;
  readonly store?: string;
  /** Of a day's rules: a new one filled in like this, which nothing saves but the player. */
  readonly filled?: NonNullable<View["felt"][number]["new_rule"]>;
  /** The answer whose row is to be in sight, and what that row stands on, which is opened to it (SC85). */
  readonly answer?: { readonly question: string; readonly on: Wire["Beside"] };
  /** Of a day: run once its Back has closed it. */
  back?(): void;
}

export interface Screen {
  readonly node: HTMLElement;
  /** The view is new, or the screen is. The node is in the page. */
  draw(view: View): void;
  /** The player hasn't finished with what is shown, so a new view waits until ctx.done(). */
  holding?(): boolean;
  /** The id of what is on it, where that is more than its row's: a tab, or what is over one. */
  where?(): string;
  /** Shows this card or place. The screen is up. */
  goTo?(to: Where): void;
  /** The place whose page it is: beside it stand that place's picture and stores. */
  readonly place?: string;
  /** The player went to something else, and the node is out of the page or about to be. */
  left?(): void;
  /** Something is over it: the node is out of sight, and will be back. */
  away?(): void;
}

/** The mix page as it stands: whose day, which mix, and for a new mix the one it was begun from and who is told what it was saved as.
 * A link out of it is left this, and Back opens it so. */
export interface DayLeft {
  readonly owner: string;
  readonly mix?: string | undefined;
  readonly from?: string | null;
  readonly made?: ((mix: string) => void) | null;
}

export interface ScreenContext {
  readonly actions: Actions;
  /** Feedback, Notifications, Another device and Sound (foot/more/). */
  readonly more: More;
  readonly art: Art;
  /** Opens a question over whatever is up: ctx.asking.open(id). */
  readonly asking: Asking;
  /** What has just opened and isn't looked at yet. */
  readonly fresh: Opened;
  readonly lightings: Lightings;
  /** Which ended jobs are still to be read. The work page is made again after every scene, so it is kept here. */
  readonly last: Last;
  /** Where the server is told of what has been in the player's view. */
  readonly sight: Sight;
  /** Where the player was last: the place, which the map's tab shows, the tab, and the day that was open over it. */
  readonly visited: { place: string | null; tab: TabId | null; day: DayLeft | null };
  /** Whether a finger is at the page. */
  readonly press: Press;
  /** The way back from a link that changed page. */
  readonly trail: Trail;
  /** The lessons: one at a time, in a box beside its thing. */
  readonly notes: Notes;
  /** One of the page's own words, from the view on screen. */
  word(id: WordId, blanks?: Record<string, string>): string;
  /** The player has finished with what the screen was holding: show what the newest view calls for. */
  done(): void;
  /** The screen has turned to another of its pages without a new view. */
  turned(): void;
  /** Leaves whatever is over the tabs, for this one. */
  toTab(tab: TabId): void;
  /** Closes what is over the town and goes to a card, a place or a store, once no scene is in front of it. */
  goTo(to: Where): void;
  /** Whether the strip holds what these ended jobs said, whole. */
  fits(view: View, ends: readonly View["ended"][number][]): boolean;
  /** Whether this job's words have been in sight there. */
  stood(end: View["ended"][number]): boolean;
  /** What would have the picture's column next, by the newest view there is, had the player gone past `past`. Null: nothing. */
  comes(past: ReadonlySet<string>): Column | null;
  /** The story's clock now, in seconds since the save began. */
  now(): number;
}

export interface ScreenRow {
  readonly id: string;
  /** The player comes back to where they had scrolled to on it. Otherwise it starts at its top. */
  readonly keepsPlace?: boolean;
  /** Only the goal stands above it, and leads nowhere: nothing goes in front of a scene. */
  readonly goalOnly?: boolean;
  when(view: View): boolean;
  make(ctx: ScreenContext): Screen;
}
