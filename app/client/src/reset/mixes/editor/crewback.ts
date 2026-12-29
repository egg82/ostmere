// The way back from a crew's day that "with {crew}" opened in the editor to the day it was opened from (818).
import { Layer } from "../../../ui/back";
import type { DayLeft } from "../../shell/screen";

export class CrewBack {
  private came: DayLeft | null = null;
  private readonly layer = new Layer(() => { this.back(); });

  constructor(private readonly resume: (left: DayLeft) => void) {}

  keep(left: DayLeft | null): void {
    this.came = left;
    this.layer.set(left !== null);
  }

  drop(): void {
    this.keep(null);
  }

  /** False: there is no day to go back to. */
  back(): boolean {
    const left = this.came;
    if (!left) return false;
    this.drop();
    this.resume(left);
    return true;
  }
}
