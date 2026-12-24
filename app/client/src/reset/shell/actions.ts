// The one way out: everything the player does goes through here, one request at a time, each with the count of the view it
// was made against, or with the count of its turn where what it acts on reads the same by then (turn/unchanged.ts; going past a
// scene, always the count of its turn: nothing in a view decided it). One card or mix put into the list is made again from the
// view held at its turn. What comes back goes to Held, and Held tells the shell.
import type { Wire } from "../../api/reset";
import type { Held } from "./held";
import type { Reply, Server } from "./server";
import type { Meant } from "./turn/meant";
import { again, stands } from "./turn/unchanged";

export type Action = Wire["ActRequest"]["action"];
type Refused = Wire["Refused"];

export class Actions {
  private last: Promise<unknown> = Promise.resolve();
  /** Told of each action that the server has done. */
  done: (action: Action) => void = () => undefined;

  constructor(private readonly server: Server, private readonly held: Held) {}

  open(): Promise<Refused | null> {
    return this.inTurn(() => this.settle(() => this.server.open()));
  }

  /** Null once it is applied and its view is held, or why nothing was. Rejects when no answer came. */
  act(action: Action, meant?: Meant): Promise<Refused | null> {
    const pressed = action.kind === "scene_shown" ? null : this.shown();
    return this.inTurn(() => {
      const now = this.held.view;
      const anew = meant && pressed && now ? again(meant, pressed, now) : null;
      const stood = anew !== null || (pressed !== null && now !== null && stands(action, pressed, now));
      const after = pressed === null ? this.count() : now && stood ? now.actions : pressed.actions;
      return this.settle(() => this.server.act({ after, action: anew ?? action }));
    }).then((refused) => {
      if (!refused) this.done(action);
      return refused;
    });
  }

  /** What a card would say of this party. Nothing is sent. */
  async party(card: string, people: string[]): Promise<Wire["Party"] | Refused | null> {
    const after = this.count();
    const got = await this.server.party({ after, card, person_ids: people });
    return got.kind === "party" ? got.party : got.kind === "refused" ? this.late(got, after) : null;
  }

  /** How things would stand after these. Nothing is saved. */
  async preview(trying: Action[]): Promise<Wire["Preview"] | Refused | null> {
    const after = this.count();
    const got = await this.server.preview({ after, trying });
    return got.kind === "preview" ? got : got.kind === "refused" ? this.late(got, after) : null;
  }

  /** The Book's words. It changes nothing, so it doesn't wait its turn. */
  async book(): Promise<Wire["BookShown"]> {
    for (;;) {
      const got = await this.server.book();
      if (got.kind === "book") return got;
    }
  }

  /** What was said on one day. It changes nothing either. */
  async day(page: string): Promise<Wire["DayShown"]["lines"]> {
    return (await this.server.day({ page_id: page })).lines;
  }

  /** What the player has opened or dismissed, so that its mark clears. */
  look(ids: Partial<Wire["LookRequest"]>): Promise<void> {
    return this.server.look({ card_ids: [], question_ids: [], page_ids: [], note_ids: [], other_ids: [], people_ids: [], talk_ids: [], end_ids: [], ...ids });
  }

  /** The look that something is gone past by: asked once more if no answer came, and `lost` if none came to that. */
  goingPast(ids: Partial<Wire["LookRequest"]>, lost: () => void): void {
    const ask = (): Promise<void> => this.look(ids);
    ask().catch(ask).catch(lost);
  }

  private count(): number {
    return this.shown().actions;
  }

  private shown(): Wire["View"] {
    const view = this.held.view;
    if (!view) throw new Error("nothing can be done before there is a view");
    return view;
  }

  private inTurn<T>(run: () => Promise<T>): Promise<T> {
    const mine = this.last.then(run, run);
    this.last = mine.catch(() => undefined);
    return mine;
  }

  /** Asks until the answer is one the page can stand on: a server still catching up applied nothing and is asked again. */
  private async settle(ask: () => Promise<Reply>): Promise<Refused | null> {
    for (;;) {
      const got = await ask();
      if (got.kind === "refused") return this.refusal(got);
      this.held.take(got);
      if (got.kind === "view") return null;
    }
  }

  /** What is only asked about doesn't wait its turn, so the view in its refusal may be older than one that has come since. */
  private late(got: Refused, after: number): Refused {
    return this.count() === after ? this.refusal(got) : got;
  }

  /** A stale page is given the view it should have had. */
  private refusal(got: Refused): Refused {
    if (got.view) this.held.take({ kind: "view", view: got.view });
    return got;
  }
}
