// The account's browsers, asked for as the part opens: each with when it was last used, this one named, and Remove. Once Remove is
// pressed its button says Keep, so that a second press where the finger is takes it back, and Remove stands to its left.
// Removing this one ends its session, so the page starts again, as today's does.
import { ApiFailure } from "../../../api/api";
import type { Device, Devices } from "../../../api/types";
import { dateOf } from "../../../game/page/format";
import { el, keyed, setText } from "../../../ui/dom";
import { button, row } from "../more/row";
import type { ScreenContext } from "../../shell/screen";
import { refusedWord, type AccountServer } from "./account";

interface Item { node: HTMLLIElement; draw(d: Device): void }

export function browsersPart(account: AccountServer, word: ScreenContext["word"], reload: () => void): HTMLElement {
  let open = false;
  const part = row("sub device-browsers", () => { open = !open; part.set(open); });
  const list = el("ul", "sm-devices");
  const note = el("p", "sm-note device-note");
  note.setAttribute("role", "status");
  part.body.append(list, note);
  part.draw(word("heading/devices_list_heading"), "");
  part.set(open);
  let devices: readonly Device[] = [];
  let asking: number | null = null;
  let busy = false;
  let items = new Map<string, Item>();

  const item = (d: Device): Item => {
    const node = el("li", "sm-item device-row"), what = el("p"), name = el("span", "device-name"), under = el("small");
    let here = d;
    const go = button("main-button", () => { void run(() => account.removeDevice(here.device_id), here.this_device); });
    const own = button("quiet-button", () => { asking = asking === here.device_id ? null : here.device_id; draw(); });
    const acts = el("div", "sm-acts");
    what.append(name, under);
    acts.append(go, own);
    node.append(what, acts);
    return {
      node,
      draw: (now) => {
        here = now;
        const asked = asking === now.device_id;
        setText(name, now.label);
        setText(under, asked ? word(now.this_device ? "devices_signs_out_this" : "devices_signs_out")
          : now.this_device ? word("devices_list_this") : word("devices_list_seen", { seen: dateOf(now.last_seen_at) }));
        setText(go, word("devices_list_remove"));
        setText(own, word(asked ? "ask_keep" : "devices_list_remove"));
        go.hidden = !asked;
        go.disabled = own.disabled = busy;
      },
    };
  };

  const draw = (): void => {
    items = keyed(list, [...devices], (d) => String(d.device_id), items, item);
    for (const d of devices) items.get(String(d.device_id))!.draw(d);
    part.draw(word("heading/devices_list_heading"), devices.length ? String(devices.length) : "");
  };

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
      if (!(e instanceof ApiFailure && e.code === "not_found")) {
        setText(note, word(refusedWord(e)));
        part.set(open = true);   // what went wrong isn't left shut away
      }
      if (!(e instanceof ApiFailure && e.code === "network")) devices = await account.devices().then((a) => a.devices, () => devices);
    }
    busy = false;
    draw();
  };

  void run(() => account.devices());
  return part.node;
}
