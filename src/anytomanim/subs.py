"""Subtitle generation — per-language + bilingual .srt from beats.json.

Timing source priority:
  1. A complete render audit (start plus measured audio duration, by beat id)
  2. the .srt manim-voiceover writes during render — its cues are grouped into
     beats by matching their TEXT against each beat's narration
  3. cumulative `audio_seconds` + a fixed inter-beat gap (estimate; warns)

Long beat lines are split at sentence punctuation into several cues whose
times are proportional to their length.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

from .caption_clock import beat_timings, parse_srt as _parse_ref_srt, spread as _spread
from .files import atomic_output

_CJK = re.compile(r"[㐀-鿿]")
MAX_CHARS = {"cjk": 22, "latin": 84}
DEFAULT_FONTSIZE = 14
# Explicit 16:9 ASS canvas: 14 units become 35px at 720p / 52.5px at 1080p.
BURN_RES_X, BURN_RES_Y = 512, 288
BURN_MARGIN = 24


def _wrap_width(text: str, fontsize: int = DEFAULT_FONTSIZE) -> list[str]:
    """Conservative em budget, including outline and font-metric headroom.

    libass also wraps at these margins. Pre-splitting handles unbroken strings;
    generation turns these lines into separate cues so bilingual stays two lines.
    """
    budget = (BURN_RES_X - 2 * BURN_MARGIN - 4) / (fontsize * 1.15)
    lines = []
    while text:
        width, cut = 0.0, 0
        for ch in text:
            units = (1.0 if unicodedata.east_asian_width(ch) in ("W", "F")
                     or ch.isupper() or ch in "mw@%" else 0.7)
            if width + units > budget and cut:
                break
            width += units
            cut += 1
        if cut < len(text):
            space = text.rfind(" ", 0, cut + 1)
            if space > 0:
                cut = space
        lines.append(text[:cut].rstrip())
        text = text[cut:].lstrip()
    return lines or [""]


def _ts(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def split_line(text: str) -> list[str]:
    """Split one beat's subtitle into cue-sized pieces at punctuation."""
    text = text.strip()
    if not text:
        return []
    cjk = bool(_CJK.search(text))
    limit = MAX_CHARS["cjk" if cjk else "latin"]
    if len(text) <= limit:
        return _wrap_width(text)
    pat = r"[^。！？；，,.!?;]+[。！？；，,.!?;]*\s*" if cjk else r"[^.!?;,]+[.!?;,]*\s*"
    parts = [p.strip() for p in re.findall(pat, text)] or [text]
    chunks, cur = [], ""
    for p in parts:
        sep = "" if cjk or not cur else " "
        if cur and len(cur) + len(sep) + len(p) > limit:
            chunks.append(cur)
            cur, sep = "", ""
        while len(p) > limit:
            if cur:
                chunks.append(cur)
                cur, sep = "", ""
            cut = limit if cjk else p.rfind(" ", 0, limit + 1)
            if cut <= 0:
                cut = limit
            chunks.append(p[:cut])
            p = p[cut:].lstrip()
        cur += sep + p
    if cur:
        chunks.append(cur)
    return [line for chunk in chunks for line in _wrap_width(chunk)]


def _fit(pieces: list[str], count: int) -> list[str]:
    """Hold a shorter translation across adjacent cues on the shared clock."""
    return [pieces[i * len(pieces) // count] for i in range(count)]


def _write_srt(cues: list[tuple[float, float, str]], out: Path) -> Path:
    body = [f"{i}\n{_ts(a)} --> {_ts(b)}\n{text}\n"
            for i, (a, b, text) in enumerate(cues, 1)]
    with atomic_output(out) as staged:
        staged.write_text("\n".join(body), encoding="utf-8")
    return out


def generate(beats_file: Path, out_dir: Path, ref_srt: Path | None = None,
             gap: float = 0.7, audit: Path | None = None) -> list[Path]:
    """-> [beats.en.srt, beats.zh.srt, beats.bilingual.srt] (langs present only)."""
    doc = json.loads(Path(beats_file).read_text())
    beats = doc["beats"]
    times, source = beat_timings(beats, ref_srt, gap, audit)
    print(f"subtitle timing: {source}", file=sys.stderr)
    language = doc.get("language", "en")
    langs = sorted({lang for beat in beats for lang in (beat.get("subtitle") or {})}) or [language]
    tracks = {lang: [] for lang in langs}
    bilingual = []
    for (start, end), beat in sorted(zip(times, beats), key=lambda row: row[0][0]):
        translations = []
        for lang in langs:
            text = ((beat.get("subtitle") or {}).get(lang) or "").strip()
            if not text and lang == language:
                text = beat["narration"]
            parts = split_line(text)
            if parts:
                translations.append(parts)
                spans = _spread(start, end, parts)
                tracks[lang].extend((a, b, p) for (a, b), p in zip(spans, parts))
        if len(langs) > 1 and translations:
            # Drive the common slots from the track that actually needs the splits.
            clock = max(translations, key=lambda parts: (len(parts), sum(map(len, parts))))
            fitted = [_fit(parts, len(clock)) for parts in translations]
            spans = _spread(start, end, clock)
            bilingual.extend((a, b, "\n".join(lines))
                             for (a, b), lines in zip(spans, zip(*fitted)))
    if bilingual:
        tracks["bilingual"] = bilingual
    # Validate every track before replacing any prior export.
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(beats_file).stem
    return [_write_srt(cues, out_dir / f"{stem}.{lang}.srt") for lang, cues in tracks.items() if cues]


def _ffmpeg_with_libass() -> str:
    """An ffmpeg binary that has the `subtitles` filter (libass)."""
    import shutil
    import subprocess
    candidates = []
    try:
        import imageio_ffmpeg
        candidates.append(imageio_ffmpeg.get_ffmpeg_exe())
    except ImportError:
        pass
    if shutil.which("ffmpeg"):
        candidates.append(shutil.which("ffmpeg"))
    for ff in candidates:
        r = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True)
        if re.search(r"\ssubtitles\s", r.stdout):
            return ff
    sys.exit("no ffmpeg with libass (subtitles filter) found — "
             "`pip install imageio-ffmpeg` (bundled build has libass)")


def burn(video: Path, srt: Path, out: Path,
         fontsize: int = DEFAULT_FONTSIZE,
         fontname: str = "Hiragino Sans GB") -> Path:
    """Hard-burn an .srt into the video (bilingual srt = stacked lines).
    fontname must cover CJK for zh/bilingual srt (macOS default: Hiragino)."""
    import subprocess
    if fontsize <= 0:
        raise ValueError("fontsize must be positive")
    style = (f"FontName={fontname},FontSize={fontsize},PlayResX={BURN_RES_X},PlayResY={BURN_RES_Y},"
             f"MarginL={BURN_MARGIN},MarginR={BURN_MARGIN},MarginV=8,"
             "OutlineColour=&H80000000,BorderStyle=1,Outline=1,Shadow=0")
    import tempfile
    # A plain relative filter filename avoids both ffmpeg escaping layers,
    # even when the source path or the temporary directory has punctuation.
    video, srt, target = Path(video).resolve(), Path(srt).resolve(), Path(out).resolve()
    with tempfile.TemporaryDirectory() as d:
        cues = [(a, b, "\n".join(part for line in text.splitlines()
                                for part in _wrap_width(line, fontsize)))
                for a, b, text in _parse_ref_srt(srt)]
        _write_srt(cues, Path(d) / "captions.srt")
        vf = f"subtitles=captions.srt:force_style='{style}'"
        subprocess.run(
            [_ffmpeg_with_libass(), "-y", "-v", "error", "-i", str(video),
             "-vf", vf, "-c:a", "copy", str(target)], check=True, cwd=d)
    return out


def mux(video: Path, srts: list[Path], out: Path) -> Path:
    """Mux .srt files as selectable mov_text subtitle tracks into an mp4."""
    import subprocess
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(video)]
    for s in srts:
        cmd += ["-i", str(s)]
    cmd += ["-map", "0:v", "-map", "0:a"]
    for i, s in enumerate(srts):
        cmd += ["-map", str(i + 1)]
    cmd += ["-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text"]
    for i, s in enumerate(srts):
        lang = s.suffixes[-2][1:] if len(s.suffixes) >= 2 else "und"
        lang = {"bilingual": "zho+eng"}.get(lang, {"zh": "zho", "en": "eng"}.get(lang, lang))
        cmd += [f"-metadata:s:s:{i}", f"language={lang}",
                f"-metadata:s:s:{i}", f"title={s.stem.split('.')[-1]}"]
    cmd += [str(out)]
    subprocess.run(cmd, check=True)
    return out
