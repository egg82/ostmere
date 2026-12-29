"""Which file shows a state (SC57, SC59): the art's third table, for a state that isn't one file of its own name."""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from ...design.records import Screen
from ..drawn import FigureView, Loop, PieceView


@dataclass(frozen=True)
class Files:
    rows: Mapping[tuple[str, str], tuple[str, Loop | None]]

    def _of(self, piece: str, state: str) -> tuple[str, Loop | None]:
        return self.rows.get((piece, state), (state, None))

    def piece(self, seen: PieceView) -> PieceView:
        if seen.state is None:
            return seen
        file, loop = self._of(seen.piece, seen.state)
        return replace(seen, state=file, loop=loop)

    def figure(self, seen: FigureView) -> FigureView:
        return replace(seen, pose=self._of(seen.sprite, seen.pose)[0])


def files_of(rows: Sequence[Screen]) -> Files:
    def loop(row: Screen) -> Loop | None:
        frames, ms = row.fields["frames"], row.fields["ms"]
        return Loop(frames, ms) if isinstance(frames, int) and isinstance(ms, int) else None
    return Files({(r.id, str(r.fields["state"])): (str(r.fields["file"]), loop(r)) for r in rows})
