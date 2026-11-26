"""Choose one clock for an entire subtitle export and allocate playable SRT cues."""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import sys

SRT_BLOCK = re.compile(
    r"(\d{2,}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2,}):(\d{2}):(\d{2})[,.](\d{3})[^\n]*\n"
    r"(.*?)(?:\n\s*\n|\Z)", re.S)
_BOOKMARK = re.compile(r"<bookmark[^>]*>")
Span = tuple[float, float]


def _norm(text: str) -> str:
    return re.sub(r"\s+", "", _BOOKMARK.sub("", text or ""))


def parse_srt(path: Path) -> list[tuple[float, float, str]]:
    cues = []
    for m in SRT_BLOCK.finditer(path.read_text(encoding="utf-8-sig")):
        h1, m1, s1, ms1, h2, m2, s2, ms2 = map(int, m.groups()[:8])
        cues.append((h1 * 3600 + m1 * 60 + s1 + ms1 / 1000,
                     h2 * 3600 + m2 * 60 + s2 + ms2 / 1000, m.group(9).strip()))
    return cues


def _validate_span(start: float, end: float) -> None:
    if not (math.isfinite(start) and math.isfinite(end) and 0 <= start < end):
        raise ValueError("timing needs finite, increasing, nonnegative timestamps")
    if round(end * 1000) <= round(start * 1000):
        raise ValueError("timing has no displayable millisecond")


def _from_audit(beats: list[dict], path: Path) -> list[Span]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("beats"), list):
        raise ValueError("audit needs a beats array")
    if data.get("partial"):
        raise ValueError("audit belongs to a partial render")
    ids = {beat["id"] for beat in beats}
    by_id = {}
    for row in data["beats"]:
        if not isinstance(row, dict) or not isinstance(row.get("beat"), str):
            raise ValueError("invalid audit row")
        if row.get("status") == "failed":
            raise ValueError("audit contains a failed beat")
        bid = row["beat"]
        if bid not in ids:
            continue
        if bid in by_id:
            raise ValueError(f"duplicate audit beat {bid}")
        start, duration = row.get("start"), row.get("audio_seconds")
        if type(start) not in (int, float) or type(duration) not in (int, float):
            raise ValueError(f"{bid} needs numeric start and audio_seconds")
        by_id[bid] = (start, start + duration)
    if by_id.keys() != ids:
        raise ValueError("audit lacks some beat ids")
    return [by_id[b["id"]] for b in beats]


def _from_reference(beats: list[dict], path: Path) -> list[Span]:
    cues = parse_srt(path)
    pos, spans = 0, []
    for beat in beats:
        required, accumulated, first = _norm(beat["narration"]), "", pos
        while pos < len(cues) and len(accumulated) < len(required):
            start, end, text = cues[pos]
            _validate_span(start, end)
            if pos and (start < cues[pos - 1][0] or end < cues[pos - 1][1]):
                raise ValueError("reference cues run backwards through the narration")
            accumulated += _norm(text)
            pos += 1
        if first == pos or accumulated != required:
            raise ValueError("reference cues do not match the narration")
        spans.append((cues[first][0], cues[pos - 1][1]))
    return spans


def _clip_spans(spans: list[Span]) -> list[Span]:
    """Cap audio at the next actual beat, retaining manifest order for the caller."""
    clipped = spans.copy()
    next_start = math.inf
    for index in sorted(range(len(spans)), key=lambda i: spans[i][0], reverse=True):
        start, end = spans[index]
        _validate_span(start, end)
        end = min(end, next_start)
        _validate_span(start, end)
        clipped[index] = start, end
        next_start = start
    return clipped


def beat_timings(beats: list[dict], ref_srt: Path | None = None,
                 gap: float = 0.7, audit: Path | None = None
                 ) -> tuple[list[Span], str]:
    """Try a complete audit, then a text-matched SRT, then a measured estimate."""
    for source, path, reader in (("audit", audit, _from_audit),
                                 ("ref-srt", ref_srt, _from_reference)):
        if path is None:
            continue
        try:
            return _clip_spans(reader(beats, path)), source
        except (ValueError, OSError, OverflowError) as exc:
            print(f"warning: {path.name}: {exc}; trying next timing source", file=sys.stderr)
    if not math.isfinite(gap) or gap < 0:
        raise ValueError("subtitle gap must be finite and nonnegative")
    print("warning: subtitle timing is ESTIMATED from audio_seconds + gap and may drift",
          file=sys.stderr)
    spans, t = [], 0.0
    for beat in beats:
        duration = float(beat.get("audio_seconds") or beat.get("est_seconds") or 8)
        end = t + duration
        _validate_span(t, end)
        spans.append((t, end))
        t = end + gap
    return spans, "estimate"


def spread(start: float, end: float, pieces: list[str]) -> list[Span]:
    """Share integer milliseconds by text length, reserving one for every cue."""
    if not pieces:
        return []
    first, last = round(start * 1000), round(end * 1000)
    available = last - first - len(pieces)
    if available < 0:
        raise ValueError(f"{last - first} milliseconds cannot display {len(pieces)} subtitle cues")
    weights = [max(1, len(p)) for p in pieces]
    total = sum(weights)
    elapsed, previous = 0, first
    out = []
    for index, weight in enumerate(weights, 1):
        elapsed += weight
        boundary = first + index + available * elapsed // total
        out.append((previous / 1000, boundary / 1000))
        previous = boundary
    return out
