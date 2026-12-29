// What the page asks of the server (app/ashfall_app/api/game), narrow enough for a fixture to stand in (fixtures/reset-server.ts).
import type { Wire } from "../../api/reset";

export type Reply = Wire["Shown"] | Wire["Refused"] | Wire["CatchingUp"];

/** Each rejects when no answer came. */
export interface Server {
  open(): Promise<Reply>;
  act(request: Wire["ActRequest"]): Promise<Reply>;
  party(request: Wire["PartyRequest"]): Promise<Wire["PartyShown"] | Wire["Refused"] | Wire["CatchingUp"]>;
  preview(request: Wire["PreviewRequest"]): Promise<Wire["Preview"] | Wire["Refused"] | Wire["CatchingUp"]>;
  times(request: Wire["TimesRequest"]): Promise<Wire["Times"] | Wire["Refused"] | Wire["CatchingUp"]>;
  /** The Book's words. Asked for when the Book is opened, and again when View.book.revision has moved. */
  book(): Promise<Wire["BookShown"] | Wire["CatchingUp"]>;
  /** What was said on one day, asked for as its page of the Book is opened. */
  day(request: Wire["DayRequest"]): Promise<Wire["DayShown"]>;
  look(request: Wire["LookRequest"]): Promise<void>;
  /** What the player wrote for the maker (POST /api/feedback). */
  feedback(text: string): Promise<void>;
  /** Whose sounds and music are heard. Asked for when "Credits" is opened. */
  credits(): Promise<Wire["Credits"]>;
}
