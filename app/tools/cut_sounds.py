"""Cut the recordings the page asks for (/assets/audio/<piece>.ogg) from their packs, as the sheets' piece rows say.

    python -m tools.cut_sounds SHEETS OUT --pack NAME=DIR [--pack ...]      # from app/; needs ffmpeg

A row is cut where it is one file used as it is (`from: owned`, its `cut` if it has one). One that is put together or drawn
is described in words, so it is listed as not cut. Packs named by number (freesound, bbc-remarc) are DIR/<number>.<ext>.
Each is brought to its kind's loudness with a plain gain. OUT holds licensed audio: never in git."""
import argparse
import json
import subprocess
import time
from pathlib import Path
from typing import Any

NUMBERED = ("freesound", "bbc-remarc")
LOUDNESS = {"bed": -28.0, "silence": -28.0, "music": -20.0, "once": -18.0}
"""LUFS (the audio-curation skill, section 4)."""
PEAK = -1.0

type Row = dict[str, Any]


def lines(path: Path) -> list[Row]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def wanted(sheets: Path) -> dict[str, str]:
    """Each piece some sound plays, with how the first of them plays it."""
    out: dict[str, str] = {}
    for f in sorted(sheets.glob("*/screen.jsonl")):
        for row in lines(f):
            asset = row.get("asset")
            for piece in [asset] if isinstance(asset, str) else asset or []:
                out.setdefault(str(piece), str(row["plays"]))
    if not out:
        raise SystemExit(f"{sheets}: no sound has an asset")
    return out


def source(row: Row, packs: dict[str, Path]) -> Path | str:
    """The file it is cut from, or why it isn't cut."""
    if row["from"] != "owned" or "parts" in row:
        return "needs_recipe"
    pack, name = str(row["pack"]), str(row["file"])
    if pack not in packs:
        return f"no_pack:{pack}"
    if pack in NUMBERED:
        found = sorted(packs[pack].glob(f"{name}.*"))
        return found[0] if found else "no_file"
    return packs[pack] / name if (packs[pack] / name).is_file() else "no_file"


def loudness(cut: list[str]) -> tuple[float, float]:
    """Integrated loudness and true peak. A second of quiet is added so that a short sound can be measured."""
    said = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *cut, "-af", "apad=pad_dur=1,loudnorm=print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True, check=True).stderr
    got = json.loads(said[said.rindex("{"):said.rindex("}") + 1])
    loud, peak = float(got["input_i"]), float(got["input_tp"])
    if not -70 < loud <= 0:
        raise SystemExit(f"loudness {loud} of {cut} is no measurement")
    return loud, peak


def make(src: Path, row: Row, plays: str, to: Path) -> None:
    span = row.get("cut")
    cut = [*(["-ss", str(span[0]), "-to", str(span[1])] if span else []), "-i", str(src)]
    loud, peak = loudness(cut)
    gain = min(LOUDNESS[plays] - loud, PEAK - peak)
    subprocess.run(["ffmpeg", "-v", "error", "-y", *cut, "-vn", "-map_metadata", "-1", "-af", f"volume={gain:.2f}dB",
                    "-ar", "44100", "-c:a", "libvorbis", "-q:a", "4", str(to)], check=True)


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("sheets", type=Path)
    args.add_argument("out", type=Path)
    args.add_argument("--pack", action="append", default=[], metavar="NAME=DIR")
    given = args.parse_args()
    packs = {name: Path(path) for name, path in (p.split("=", 1) for p in given.pack)}
    rows = {str(r["id"]): r for f in sorted(given.sheets.glob("pieces*.jsonl")) for r in lines(f)}
    pieces = wanted(given.sheets)
    given.out.mkdir(parents=True, exist_ok=True)
    print(f"event=start wanted={len(pieces)}")
    began, made = time.monotonic(), list[Path]()
    for piece, plays in sorted(pieces.items()):
        src = source(rows[piece], packs)
        if isinstance(src, str):
            print(f"event=not_cut piece={piece} why={src}")
            continue
        to = given.out / f"{piece}.ogg"
        make(src, rows[piece], plays, to)
        made.append(to)
    print(f"event=finish made={len(made)} not_cut={len(pieces) - len(made)} bytes={sum(f.stat().st_size for f in made)} seconds={time.monotonic() - began:.0f}")


if __name__ == "__main__":
    main()
