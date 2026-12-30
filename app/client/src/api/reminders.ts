// PUT and DELETE /api/reminders (contract/account/reminders.txt, "Reminders"): the endpoint only ever in a body.
import type { Subscribed } from "../app/push";
import { ApiFailure, request } from "./api";
import type { components } from "../../generated/schema";

/** What this browser has on: the absence reminder (after_hours null: off), the five kinds of notice, and the one notification
 * times (send_from_hour up to send_until_hour; equal: any time) that hold for all. */
export type Reminder = components["schemas"]["Reminder"];
/** What is asked for. A kind that is left out stays as the browser has it. */
export type Choice = Omit<components["schemas"]["ReminderOn"], keyof Subscribed | "tz">;

export interface RemindersApi {
  /** On as `choice` says, or with null the browser's stored choice; null when it is not on (404). */
  put(keys: Subscribed, tz: string, choice: Choice | null): Promise<Reminder | null>;
  off(endpoint: string): Promise<void>;
}

const JSON_HEADERS = { "Content-Type": "application/json" } as const;

export const httpReminders: RemindersApi = {
  async put(keys, tz, choice) {
    try {
      const body = { ...keys, tz, ...choice };   // a field that a pod of the build before doesn't know is refused, so none is sent as null
      const r = await request("/api/reminders", { method: "PUT", headers: JSON_HEADERS, body: JSON.stringify(body) });
      return (await r.json()) as Reminder;
    } catch (e) {
      if (choice === null && e instanceof ApiFailure && e.code === "not_found") return null;
      throw e;
    }
  },
  async off(endpoint) {
    await request("/api/reminders", { method: "DELETE", headers: JSON_HEADERS, body: JSON.stringify({ endpoint }) });
  },
};
