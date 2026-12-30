// What the player has asked for and no answer has come to, in the order it was asked: the page is drawn as if it were done already.
import type { View } from "../screen";
import { expected } from "./expected/index";
import type { Wish } from "./wishes";

export interface Ask {
  /** What it asks for, worked out from the view that those before it leave. */
  wish: Wish;
  /** The story's clock as it was asked. */
  readonly at: number;
  /** The count it was sent with, once it is on its way: a view past that has it already. */
  after: number | null;
}

export class Asked {
  private list: Ask[] = [];

  get any(): boolean { return this.list.length > 0; }

  add(ask: Ask, first: boolean): void { this.list = first ? [ask, ...this.list] : [...this.list, ask]; }

  /** False: it was gone already. */
  drop(ask: Ask): boolean {
    const had = this.list.length;
    this.list = this.list.filter((a) => a !== ask);
    return this.list.length < had;
  }

  /** The server's view with all of it done. */
  over(theirs: View): View {
    return this.list.reduce((view, { wish, at, after }) => {
      const action = after !== null && theirs.actions > after ? null : wish(view);
      return action ? expected(view, action, at) : view;
    }, theirs);
  }
}

/** Whether `got` was made before `held`: requests that are out together may be answered in any order. */
export const older = (got: View, held: View): boolean => got.actions < held.actions || got.actions === held.actions && got.at < held.at;
