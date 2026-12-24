// An account for the fixture page and the tests: made-up codes, words and browsers.
import type { Device } from "../src/api/types";
import type { AccountServer } from "../src/reset/foot/device/account";

const seen = (device_id: number, label: string, last_seen_at: string, this_device = false): Device =>
  ({ device_id, label, created_at: "2026-01-02T03:04:05Z", last_seen_at, this_device });

export const CODE = "MADEUP42";
export const WORDS = "otter-basin-lantern-quill";

export function fixtureAccount(): AccountServer {
  let hasWords = false;
  let devices = [seen(1, "Firefox on Linux", "2026-03-04T05:06:07Z", true), seen(2, "Safari on a phone", "2026-02-03T04:05:06Z")];
  return {
    me: () => Promise.resolve({ account: { has_words: hasWords } } as Awaited<ReturnType<AccountServer["me"]>>),
    makeCode: () => Promise.resolve({ transfer_code: CODE, expires_in_s: 600, join_url: `http://made.up/#join=${CODE}`, qr: ["101", "010", "101"] }),
    makeWords: () => { hasWords = true; return Promise.resolve({ words: WORDS, label: "Ostmere" }); },
    devices: () => Promise.resolve({ devices }),
    removeDevice: (id) => { devices = devices.filter((d) => d.device_id !== id); return Promise.resolve({ devices }); },
  };
}
