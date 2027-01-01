"""Which file shows a state (SC57, SC59): the art's third table, for a state that isn't one file of its own name."""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from ...design.records import Screen
from ...design.sides import point
from ..drawn import FigureView, Layer, Loop, PieceView


@dataclass(frozen=True)
class Files:
    rows: Mapping[tuple[str, str], tuple[str, Loop | None]]
    flames: Mapping[tuple[str, str], str]
    """By a piece and a state of it in which something burns: the drawing that has only that, which the night doesn't dim."""
    sizes: Mapping[tuple[str, str | None], tuple[int, int]]
    """By a piece and a state, where a row says it: the width and height of what is solid of the drawing, up from its foot."""

    def _of(self, piece: str, state: str) -> tuple[str, Loop | None]:
        return self.rows.get((piece, state), (state, None))

    def piece(self, seen: PieceView) -> PieceView:
        if seen.state is None:
            return seen
        file, loop = self._of(seen.piece, seen.state)
        return replace(seen, state=file, loop=loop)

    def figure(self, seen: FigureView) -> FigureView:
        return replace(seen, pose=self._of(seen.sprite, seen.pose)[0])

    def held(self, seen: FigureView) -> tuple[PieceView, ...]:
        """What burns in somebody's hands. `seen` is before `figure` names its file."""
        flames = self.flames.get((seen.sprite, seen.pose))
        return () if flames is None else (PieceView(seen.sprite, flames, seen.x, seen.y, layer=Layer.FLAME),)


def files_of(rows: Sequence[Screen]) -> Files:
    def loop(row: Screen) -> Loop | None:
        frames, ms = row.fields["frames"], row.fields["ms"]
        return Loop(frames, ms) if isinstance(frames, int) and isinstance(ms, int) else None
    return Files({(r.id, str(r.fields["state"])): (str(r.fields["file"]), loop(r)) for r in rows},
                 {(r.id, str(r.fields["state"])): str(r.fields["flames"]) for r in rows if r.fields.get("flames")},
                 {(r.id, str(r.fields["state"])): point(r.fields["size"]) for r in rows if r.fields.get("size")})
