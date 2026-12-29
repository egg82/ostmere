"""List the reset sheets' sounds that play as silence because no recording is picked for them (SC74). Ids only.

    python -m tools.unpicked_sounds [SHEETS]      # from app/; SHEETS is content/reset/sheets
"""
import json
import sys
from pathlib import Path

SHEETS = Path(__file__).resolve().parents[2] / "content" / "reset" / "sheets"


def unpicked(sheets: Path) -> list[str]:
    records = {
        f"{path.parent.name}/{row['id']}": row
        for path in sorted(sheets.glob("*/screen.jsonl"))
        for row in map(json.loads, path.read_text(encoding="utf-8").splitlines())
        if "sound" in row
    }
    if not records:
        raise SystemExit(f"{sheets}: no sounds")

    def silent(row: dict[str, object]) -> bool:
        if "same_as" in row:
            return silent(records[str(row["same_as"])])
        # a stop, and a silence with nothing of its own, have nothing to pick
        wanted = "piece" in row or str(row["sound"]).startswith("missing:") or row["plays"] not in ("stop", "silence")
        return wanted and not row.get("asset")

    return [name for name, row in records.items() if silent(row)]


if __name__ == "__main__":
    print(*unpicked(Path(sys.argv[1]) if len(sys.argv) > 1 else SHEETS), sep="\n")
