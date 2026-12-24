"""
The build queue chart: slots, running claims and the waiting claims in grant order, as an SVG.
Pure: it draws a BuildState, a stamp and a time, and reads no file.
"""
from dataclasses import dataclass
from html        import escape
from typing      import Self

from _build_state import BuildState, Claim

WIDTH:   int = 760
BOX:     int = 220
DEEP:    int = 96
GAP:     int = 10
LEFT:    int = 20
ROW:     int = 26
MAX_ROWS: int = 12
AMBER:   str = "#ff9f0a"
GREY:    str = "#8e8e93"


@dataclass(frozen=True)
class Slot:
    kind:  str
    span:  int          = 1
    claim: Claim | None = None
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Row:
    claim: Claim
    notes: tuple[str, ...]
    amber: bool = False
    line:  bool = False


@dataclass(frozen=True)
class BuildChart:
    stamp:   str
    now:     float
    counts:  str
    allowed: str
    slots:   tuple[Slot, ...]
    rows:    tuple[Row, ...]
    more:    int
    colors:  dict[str, str]
    dots:    dict[str, str]

    @classmethod
    def from_state(cls, state: BuildState, stamp: str, now: float, colors: dict[str, str] | None = None, dots: dict[str, str] | None = None) -> Self:
        counts = f"Running {len(state.running)}, waiting {len(state.waiting)}"
        return cls(stamp, now, counts, cls._allowed(state), cls._slots(state, now), *cls._rows(state, now), colors or {}, dots or {})

    @staticmethod
    def _allowed(state: BuildState) -> str:
        controls, limit = state.controls, state.controls.limit
        gate = "entrance open" if controls.entrance is None else f"entrance closed at {controls.entrance}"
        if not controls.enforce:
            return f"Not enforced: builds start without waiting, and nothing is recorded. {gate}"
        match limit:
            case None: base = "No limit"
            case 0:    base = "No builds start (limit 0)"
            case _:    base = f"Limit {limit}"
        heat = ""
        if state.effective is not None and state.effective != limit:
            heat = f", {state.effective or 'none'} in force: the Mac's heat is {state.heat_name}"
        return f"{base}{heat}. Enforced, {gate}"

    @staticmethod
    def _slots(state: BuildState, now: float) -> tuple[Slot, ...]:
        limit, effective = state.controls.limit, state.effective
        counted          = state.controls.enforce and limit is not None
        slots: list[Slot] = []
        used = 0
        for claim in state.running:
            span  = min(claim.size, limit) if counted and limit else claim.size
            notes = []
            if claim.size > span:
                notes.append("heavy: runs alone")
            if counted and effective is not None and used + span > effective:
                notes.append("running over the limit")
            if claim.is_gone(now):
                notes.append("past its time")
            slots.append(Slot("running", span, claim, tuple(notes)))
            used += span
        if counted and limit is not None:
            force = limit if effective is None else effective
            slots += [Slot("free")] * max(force - used, 0)
            slots += [Slot("lost", 1, None, (state.heat_name,))] * max(max(limit, used) - max(force, used), 0)
        return tuple(slots)

    @staticmethod
    def _rows(state: BuildState, now: float) -> tuple[tuple[Row, ...], int]:
        queue   = [claim for claim in state.waiting if not state.at_entrance(claim)] + [claim for claim in state.waiting if state.at_entrance(claim)]
        heat    = set(state.held_by_heat(now))
        blocker = state.holds_back(now) if state.controls.enforce else None
        limit   = state.effective
        after   = False
        rows: list[Row] = []
        for claim in queue:
            notes, amber, line = [], False, False
            if state.at_entrance(claim):
                notes.append("held at the entrance")
            elif claim in heat and state.controls.enforce:
                notes.append("held by the heat alone")
                amber = True
            elif claim is blocker:
                notes.append("doesn't fit: holds back those below")
                amber, line, after = True, True, True
            elif after and state.fits(claim, limit, now=now):
                notes.append("would fit, but waits behind it")
            rows.append(Row(claim, tuple(notes), amber, line))
        return tuple(rows[:MAX_ROWS]), max(len(rows) - MAX_ROWS, 0)

    def to_svg(self) -> str:
        top   = 118
        boxes = self._boxes(top)
        base  = top + DEEP + 40
        rows  = self._row_svg(base)
        more  = f'<text x="{LEFT}" y="{base + ROW * len(self.rows) + 14}" fill="{GREY}" font-size="12">+{self.more} more</text>' if self.more else ""
        height = base + ROW * len(self.rows) + (36 if self.more else 20)
        head = (
            f'<text x="{LEFT}" y="30" fill="#f2f2f7" font-size="18" font-weight="bold">Build queue</text>'
            f'<text x="{WIDTH - LEFT}" y="30" fill="{GREY}" font-size="11" text-anchor="end">as of {escape(self.stamp)}</text>'
            f'<text x="{LEFT}" y="62" fill="#f2f2f7" font-size="15">{escape(self.counts)}</text>'
            f'<text x="{LEFT}" y="84" fill="#aeaeb2" font-size="12">{escape(self.allowed)}</text>'
            f'<text x="{LEFT}" y="{top + DEEP + 22}" fill="{GREY}" font-size="12">Waiting, in the order they will be granted</text>'
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" font-family="-apple-system, Helvetica, sans-serif">'
            f'<rect width="{WIDTH}" height="{height}" fill="#1c1c1e"/>{head}{boxes}{rows}{more}</svg>\n'
        )

    def _boxes(self, top: int) -> str:
        parts, x = [], LEFT
        for slot in self.slots:
            width = slot.span * BOX + (slot.span - 1) * GAP
            parts.append(self._box(slot, x, top, width))
            x += width + GAP
        return "".join(parts)

    def _box(self, slot: Slot, x: int, y: int, width: int) -> str:
        title = f"{escape(slot.claim.item)} {escape(slot.claim.address)}" if slot.claim else ""
        match slot.kind:
            case "running":
                color  = self.colors.get(slot.claim.code, GREY) if slot.claim else GREY
                lines  = [f"{slot.claim.item} · {slot.claim.address}", f"{slot.claim.priority} · size {slot.claim.size}", f"running {max(int((self.now - slot.claim.since) // 60), 0)} min", *slot.notes] if slot.claim else []
                shape  = f'<rect x="{x}" y="{y}" width="{width}" height="{DEEP}" rx="6" fill="{color}" fill-opacity="0.85"/>'
                fills  = ["#1c1c1e"] * 3 + [AMBER]
                if slot.notes:  # the warnings sit amber on a dark band across the foot of the box
                    shape += f'<rect x="{x}" y="{y + 56}" width="{width}" height="{DEEP - 56}" rx="6" fill="#1c1c1e" fill-opacity="0.9"/>'
            case "lost":
                lines  = ["lost to the heat", *slot.notes]
                shape  = f'<rect x="{x}" y="{y}" width="{width}" height="{DEEP}" rx="6" fill="none" stroke="{AMBER}" stroke-width="2" stroke-dasharray="6 4"/>'
                fills  = [AMBER] * 2
            case _:
                lines  = ["free"]
                shape  = f'<rect x="{x}" y="{y}" width="{width}" height="{DEEP}" rx="6" fill="none" stroke="{GREY}" stroke-width="2"/>'
                fills  = [GREY]
        text = "".join(f'<text x="{x + 8}" y="{y + 20 + 16 * index}" fill="{fills[min(index, len(fills) - 1)]}" font-size="12">{escape(line)}</text>' for index, line in enumerate(lines))
        return f"<g><title>{title}</title>{shape}{text}</g>"

    def _row_svg(self, base: int) -> str:
        parts = []
        for index, row in enumerate(self.rows):
            y     = base + ROW * index
            claim = row.claim
            color = self.colors.get(claim.code, GREY)
            dot   = self.dots.get(claim.priority, GREY)
            waited = max(int((self.now - claim.time) // 60), 0)
            text  = f"{index + 1}. {claim.item} · {claim.address} · size {claim.size} · {claim.priority} · waited {waited} min"
            parts.append(
                f'<rect x="{LEFT}" y="{y - 12}" width="6" height="18" fill="{color}"/><circle cx="{LEFT + 20}" cy="{y - 3}" r="5" fill="{dot}"/>'
                f'<text x="{LEFT + 34}" y="{y}" fill="#f2f2f7" font-size="12">{escape(text)}</text>'
                + "".join(f'<text x="{WIDTH - LEFT}" y="{y}" fill="{AMBER if row.amber else GREY}" font-size="11" text-anchor="end">{escape(note)}</text>' for note in row.notes)
            )
            if row.line:
                parts.append(f'<line x1="{LEFT}" x2="{WIDTH - LEFT}" y1="{y + 8}" y2="{y + 8}" stroke="{AMBER}" stroke-dasharray="6 4"/>')
        return "".join(parts)
