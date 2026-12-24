// The account's browsers, asked for as the sheet opens: each with when it was last used, this one named, and Remove, which asks first.
// Removing this one ends its session, so the page starts again, as today's does.
import { ApiFailure } from "../../../api/api";
import type { Device, Devices } from "../../../api/types";
import { dateOf } from "../../../game/page/format";
import { el, setText } from "../../../ui/dom";
import { refusedWord, type AccountServer } from "../../shell/account";
import type { ScreenContext } from "../../shell/screen";

export function browsersPart(account: AccountServer, word: ScreenContext["word"], reload: () => void): HTMLElement {
  const node = el("section", "device-part device-browsers");
  const list = el("ul", "device-list");
  const note = el("p", "device-note");
  note.setAttribute("role", "status");
  node.append(el("h3", "device-heading", word("heading/devices_list_heading")), el("p", "device-lead", word("devices_list_lead")), list, note);
  let devices: readonly Device[] = [];
  let asking: number | null = null;   // the row whose Remove asks once more
  let busy = false;

  const tap = (className: string, text: string, then: () => void): HTMLButtonElement => {
    const button = el("button", className, text);
    button.type = "button";
    button.disabled = busy;
    button.addEventListener("click", then);
    return button;
  };

  const row = (d: Device): HTMLLIElement => {
    const li = el("li", "device-row");
    const what = el("p", "device-what");
    what.append(el("span", "device-name", d.label));
    if (d.this_device) what.append(el("span", "device-this", word("devices_list_this")));
    li.append(what, el("p", "device-seen", word("devices_list_seen", { seen: dateOf(d.last_seen_at) })));
    const acts = el("div", "device-acts");
    if (asking === d.device_id) {
      li.append(el("p", "device-ask", word("devices_list_remove_ask")));
      acts.append(tap("quiet-button", word("devices_list_remove_no"), () => { asking = null; draw(); }),
        tap("main-button", word("devices_list_remove_yes"), () => { void run(() => account.removeDevice(d.device_id), d.this_device); }));
    } else {
      acts.append(tap("quiet-button", word("devices_list_remove"), () => { asking = d.device_id; draw(); }));
    }
    li.append(acts);
    return li;
  };

  const draw = (): void => { list.replaceChildren(...devices.map(row)); };

  /** `signedOut`: the ask removes this browser. */
  const run = async (ask: () => Promise<Devices>, signedOut = false): Promise<void> => {
    busy = true;
    draw();
    setText(note, "");
    try {
      const answer = await ask();
      if (signedOut) {
        reload();
        return;
      }
      devices = answer.devices;
      asking = null;
    } catch (e) {
      // not_found: it was gone already, and the list asked for again says so
      if (!(e instanceof ApiFailure && e.code === "not_found")) setText(note, word(refusedWord(e)));
      if (!(e instanceof ApiFailure && e.code === "network")) devices = await account.devices().then((a) => a.devices, () => devices);
    }
    busy = false;
    draw();
  };

  void run(() => account.devices());
  return node;
}
