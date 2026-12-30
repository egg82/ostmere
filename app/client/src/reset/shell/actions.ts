// The one way out: everything the player does goes through here, one request at a time, each with the count of the view it
// was made against, or with the count of its turn where what it acts on reads the same by then (turn/unchanged.ts; going past a
// scene, always the count of its turn: nothing in a view decided it). What comes back goes to Held, and Held tells the shell.
// An `open` holds up nothing: it goes out beside an action, and whichever answer is older than what is held is dropped.
// What was read (lines, end screens, a scene's end) is kept until the server has confirmed it, and goes again with the next request.
import type { Wire } from "../../api/reset";
import type { Held } from "./held";
import type { Reply, Server } from "./server";
import { type Ask, older } from "./turn/asked";
import { stands } from "./turn/unchanged";
import type { Wish } from "./turn/wishes";

export type Action = Wire["ActRequest"]["action"];
type Refused = Wire["Refused"];
/** What of a mix may be asked for again as the same request: asked twice it is meant once. A second tap on a card is a second tap. */
const ONCE: ReadonlySet<Action["kind"]> = new Set(["save_mix", "save_own", "run_mix", "delete_mix", "new_town_mix"]);

export class Actions {
  private last: Promise<unknown> = Promise.resolve();
  private opening: Promise<unknown> = Promise.resolve();
  /** Settles once the words reported so far are heard, or won't be. A scene's end goes after them, as it came after them. */
  private words: Promise<unknown> = Promise.resolve();
  /** Reported as read, with no confirmation: LookRequest.talk_ids and end_ids, and the scenes of scene_shown. */
  private readonly lines = new Set<string>();
  private readonly edges = new Set<string>();
  private readonly scenes = new Set<string>();
  /** The last of ONCE that got no answer, and the count it was made against: by that the server knows it again (game/counts.py). */
  private unheard: { asked: string; after: number } | null = null;
  /** Told of each action that the server has done. */
  done: (action: Action) => void = () => undefined;

  constructor(private readonly server: Server, private readonly held: Held) {}

  open(): Promise<Refused | null> {
    const mine = this.inTurn(() => this.resend()).then(() => this.settle(() => this.server.open()));
    this.opening = Promise.allSettled([this.opening, mine]);
    return mine;
  }

  /** Null once it is applied and its view is held, or why nothing was. Rejects when no answer came. `own`: it was made on what the
   * page's last answer left, told yet or not. `ask`: what the page shows of it already. */
  act(action: Action, own = false, ask: Ask | null = null): Promise<Refused | null> {
    const behind = this.held.asking && this.held.latest?.kind === "view" ? this.held.latest.view : null;
    const pressed = action.kind === "scene_shown" ? null : (own ? null : this.held.told) ?? this.shown();
    const mine = ask ?? (action.kind === "scene_shown" ? null : this.held.ask(() => action));
    return this.inTurn(async () => {
      if (action.kind === "scene_shown") await this.words;
      await this.resend(action.kind === "scene_shown" ? action.scene_id : null);
      if (action.kind === "scene_shown") return this.sceneShown(action.scene_id);
      const now = this.held.view;
      const after = pressed === null ? this.count() : now && (stands(action, pressed, now) || behind && stands(action, behind, now)) ? now.actions : pressed.actions;
      return this.acted(after, action, mine);
    }).finally(() => { if (mine) this.held.settled(mine); }).then((refused) => {
      if (!refused) this.done(action);
      return refused;
    });
  }

  private async acted(after: number, action: Action, mine: Ask | null): Promise<Refused | null> {
    const asked = JSON.stringify(action);
    const request = { after: this.unheard?.asked === asked ? this.unheard.after : after, action };
    if (mine) Object.assign(mine, { after: request.after, wish: () => action });
    try {
      const refused = await this.settle(() => this.server.act(request), mine);
      this.unheard = null;
      return refused;
    } catch (lost) {
      if (ONCE.has(action.kind)) this.unheard = { asked, after: request.after };
      throw lost;
    }
  }

  /** What a card would say of this party. Nothing is sent. */
  async party(card: string, people: string[]): Promise<Wire["Party"] | Refused | null> {
    const after = this.count();
    const got = await this.server.party({ after, card, person_ids: people });
    return got.kind === "party" ? got.party : got.kind === "refused" ? this.late(got, after) : null;
  }

  /** How things would stand after these. Nothing is saved. */
  async preview(trying: Action[], asSaved = false): Promise<Wire["Preview"] | Refused | null> {
    const after = this.count();
    const got = await this.server.preview({ after, trying, as_saved: asSaved });
    return got.kind === "preview" ? got : got.kind === "refused" ? this.late(got, after) : null;
  }

  /** When the card would be done after each of these by itself. Nothing is saved. */
  async times(card: string, trying: Action[]): Promise<Wire["Times"] | Refused | null> {
    const after = this.count();
    const got = await this.server.times({ after, card, trying });
    return got.kind === "times" ? got : got.kind === "refused" ? this.late(got, after) : null;
  }

  /** The Book's words. It changes nothing, so it doesn't wait its turn. */
  async book(): Promise<Wire["BookShown"]> {
    for (;;) {
      const got = await this.server.book();
      if (got.kind === "book") return got;
    }
  }

  /** What was said on one day. It changes nothing either. */
  async day(page: string): Promise<Wire["DayShown"]["said"]> {
    return (await this.server.day({ page_id: page })).said;
  }

  /** What the player has opened or dismissed, so that its mark clears. */
  look(ids: Partial<Wire["LookRequest"]>): Promise<void> {
    const talk_ids = [...new Set([...this.lines, ...(ids.talk_ids ?? [])])], end_ids = [...new Set([...this.edges, ...(ids.end_ids ?? [])])];
    this.lines.clear();
    this.edges.clear();
    const sent = this.server.look({ card_ids: [], question_ids: [], page_ids: [], note_ids: [], other_ids: [], people_ids: [], used_ids: [], ...ids, talk_ids, end_ids })
      .catch((lost: unknown) => {
        for (const id of talk_ids) this.lines.add(id);
        for (const id of end_ids) this.edges.add(id);
        throw lost;
      });
    if (talk_ids.length) this.words = Promise.allSettled([this.words, sent]);
    return sent;
  }

  /** The look that something is gone past by: asked once more if no answer came, and `lost` if none came to that. */
  goingPast(ids: Partial<Wire["LookRequest"]>, lost: () => void): void {
    const ask = (): Promise<void> => this.look(ids);
    ask().catch(ask).catch(lost);
  }

  /** An answer has come that the page hasn't been told yet (Held.tellWhen). */
  get untold(): boolean { return this.held.view !== this.held.told; }

  /** The last view there was, told yet or not: what a tap that waited its turn is worked out from. */
  get view(): Wire["View"] | null { return this.held.view; }

  /** The server's view that the page was last told. */
  get told(): Wire["View"] | null { return this.held.told; }

  /** What the page shows as done before it is sent (Held.ask), and what of that isn't sent after all. */
  ask(wish: Wish, first = false): Ask { return this.held.ask(wish, first); }
  unask(ask: Ask): void { this.held.settled(ask); }

  /** Settles once all that has been asked for so far is held, or won't come. */
  answered(): Promise<unknown> { return Promise.allSettled([this.last, this.opening]); }

  /** The last action's place in the line, which settles with it. */
  get turn(): Promise<unknown> { return this.last; }

  /** What no answer has confirmed, ahead of a request, so that what comes back is made knowing it. Lost again, it stays kept and the
   * request goes all the same. `but`: the scene whose end is about to be told. */
  private async resend(but: string | null = null): Promise<void> {
    if (this.lines.size + this.edges.size > 0) await this.look({}).catch(() => undefined);
    for (const scene of this.scenes) if (scene !== but) await this.sceneShown(scene).catch(() => undefined);
  }

  /** Confirmed: applied, or `gone`, which says the server has it already. */
  private async sceneShown(scene_id: string): Promise<Refused | null> {
    this.scenes.add(scene_id);
    const after = this.count();
    const refused = await this.settle(() => this.server.act({ after, action: { kind: "scene_shown", scene_id } }));
    if (!refused || refused.why === "gone") this.scenes.delete(scene_id);
    return refused;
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
  private async settle(ask: () => Promise<Reply>, mine: Ask | null = null): Promise<Refused | null> {
    for (;;) {
      const since = this.held.view, got = await ask();
      if (got.kind === "refused") return this.refusal(got, since, mine);
      if (this.fresh(got.kind === "view" ? got.view : null, since)) this.held.take(got, mine);
      if (got.kind === "view") return null;
    }
  }

  /** What is only asked about doesn't wait its turn, so the view in its refusal may be older than one that has come since. */
  private late(got: Refused, after: number): Refused {
    return this.count() === after ? this.refusal(got) : got;
  }

  /** Not overtaken: nothing came since it was asked for, or what came is no newer. Null: the server is still catching up. */
  private fresh(got: Wire["View"] | null, since: Wire["View"] | null): boolean {
    const held = this.held.view;
    return held === since || held === null || got !== null && !older(got, held);
  }

  /** A stale page is given the view it should have had. */
  private refusal(got: Refused, since = this.held.view, mine: Ask | null = null): Refused {
    if (got.view && this.fresh(got.view, since)) this.held.take({ kind: "view", view: got.view }, mine);
    return got;
  }
}
