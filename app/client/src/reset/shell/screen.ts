// What a screen is, and what it is given.
import type { Wire } from "../../api/reset";
import type { Actions } from "./actions";
import type { Art } from "./art";
import type { WordId } from "./words";

export type View = Wire["View"];

export interface Screen {
  readonly node: HTMLElement;
  /** The view is new, or the screen is. The node is in the page. */
  draw(view: View): void;
  /** The player hasn't finished with what is shown, so a new view waits until ctx.done(). */
  holding?(): boolean;
  /** The player went to something else, and the node is out of the page or about to be. */
  left?(): void;
}

export interface ScreenContext {
  readonly actions: Actions;
  readonly art: Art;
  /** One of the page's own words, from the view on screen. */
  word(id: WordId, blanks?: Record<string, string>): string;
  /** The player has finished with what the screen was holding: show what the newest view calls for. */
  done(): void;
  /** The story's clock now, in seconds since the save began. */
  now(): number;
}

export interface ScreenRow {
  readonly id: string;
  when(view: View): boolean;
  make(ctx: ScreenContext): Screen;
}
