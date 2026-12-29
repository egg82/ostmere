// The new game's page. It stands beside today's (src/main.ts) until the new game replaces it, and shares by import what fits.
//
// To add a screen:
//  1. Write it in a directory of its own here: a function from the ScreenContext (shell/screen.ts) to a Screen, drawn from the View alone.
//  2. draw(view) is called for every new view: put right what changed, and keep nothing that the next view leaves out.
//  3. Add its row to screens() (shell/screens.ts), where the first whose `when` holds is up, or to TABS (shell/home.ts) for a tab.
//  4. Send what the player does through ctx.actions (shell/actions.ts), which adds the count; it answers null, or why it was refused.
//  5. Words come from the payload, or by their id in content/reset/sheets/ui-words-*.jsonl: ctx.word("next") (shell/words.ts).
//  6. Pictures are Pictured (scene/picture.ts), files are named in shell/art.ts, and a face is face() (scene/face.ts).
//  7. A page the player opens over another is a Layer (../ui/back.ts), so back closes it.
//  8. Its CSS goes in css/, imported below, on the tokens; .main-button and .quiet-button (css/shell.css) are the two kinds of button.
//  9. See it: `npm run build:fixtures`, serve build-dev/, open reset.html#open=<a file in fixtures/reset>&then=<the next ones, by commas>.
// 10. Test it in test/reset/ on the same payloads (test/reset/page.ts), and look at it at 360 px, in grey and at twice the text size.
import "../css/cards.css";
import "../css/shared/tab-signs.css";
import "./css/shell.css";
import "./css/head.css";
import "./css/scene/scene.css";
import "./css/scene/picture.css";
import "./css/questions.css";
import "./css/work.css";
import "./css/queue.css";
import "./css/party.css";
import "./css/mixes.css";
import "./css/rules.css";
import "../css/shared/handle.css";
import "./css/moves.css";
import "./css/places.css";
import "./css/map.css";
import "./css/talk.css";
import "./css/sound.css";
import "./css/pick.css";
import "./css/book.css";
import "../marks/marks.css";
import "./css/foot.css";
import "../reminders.css";
import "./css/frame.css";
import "./css/phone.css";
import "./css/lit.css";
import { httpApi } from "../api/api";
import { initTelemetry } from "../telemetry";
import { walkOffStale } from "../ui/back";
import { Actions } from "./shell/actions";
import type { AccountServer } from "./foot/device/account";
import type { Art } from "./shell/art";
import { Held } from "./shell/held";
import { keepUp } from "./keep";
import { renewing } from "./renew";
import type { ScreenRow } from "./shell/screen";
import type { Server } from "./shell/server";
import { Shell } from "./shell/shell";
import { moveEndless } from "./motion/endless";
import { pageSound } from "./sound/sound";

/** The longest the first view waits for the page's own faces. */
const FACES_MS = 1500;

/** Opens the save and shows it in `root`. */
export async function start(root: HTMLElement, server: Server, art: Art, pages?: readonly ScreenRow[], account: AccountServer = httpApi): Promise<void> {
  initTelemetry();   // the server's config turns Umami off, as on today's page
  walkOffStale();
  history.scrollRestoration = "manual";   // each step back puts the page where it was itself
  const held = new Held();
  const renewal = renewing(server, account);
  const actions = new Actions(renewal.server, held);
  renewal.watch(new Shell(root, held, actions, art, renewal.server, renewal.account, pages));
  moveEndless(document);
  pageSound(held);
  keepUp(held, actions);
  // What a job said is measured as the first view is drawn: in the wrong face it would not be the page's own rows. A slow line
  // doesn't hold the game up for it.
  const faces = Promise.allSettled(["400", "italic 400", "500"].map((face) => document.fonts.load(`${face} 1em "Alegreya Sans"`)));
  await Promise.race([faces, new Promise((r) => { window.setTimeout(r, FACES_MS); })]);
  await actions.open();
}
