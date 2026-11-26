"""Exercise the public subtitles CLI against either source tree with fixed inputs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile


RULER = re.compile(r"^(\d+):(\d\d):(\d\d),(\d{3}) --> (\d+):(\d\d):(\d\d),(\d{3})$", re.M)
LONG_LINE = "观测波形中的持续变化并标出每一段旁白的开始和结束。" * 3


def ms(groups):
    h, m, s, frac = map(int, groups)
    return ((h * 60 + m) * 60 + s) * 1000 + frac


def fixtures():
    beat = dict(id="b01", narration="看", audio_seconds=2)
    audit_row = dict(beat="b01", start=1, audio_seconds=2)
    ref = "1\n00:00:04,000 --> 00:00:06,000\n看\n"
    asymmetric = dict(beat, subtitle={"en": "A", "zh": LONG_LINE})

    def case(name, beats, source, intervals, audit=None, reference=None, tracks=None):
        return dict(name=name, manifest=dict(language="zh", beats=beats),
                    audit=audit, reference=reference, tracks=tracks or ["zh"],
                    expected_source=source, expected_intervals=intervals)

    cases = [
        case("complete-audit", [beat], "audit", [[1000, 3000]], {"beats": [audit_row]}, ref),
        case("reference-only", [beat], "ref-srt", [[4000, 6000]], reference=ref),
        case("estimate-only", [beat], "estimate", [[0, 2000]]),
        case("reordered-beats", [beat, dict(beat, id="b02", narration="听")], "audit",
             [[0, 1000], [2300, 4300]], {"beats": [
                 dict(beat="b02", start=0, audio_seconds=1), dict(audit_row, start=2.3)]}),
        case("bilingual-short-translation", [asymmetric], "audit", [[1000, 3000]],
             {"beats": [audit_row]}, tracks=["zh", "en", "bilingual"]),
        case("partial-render", [beat], "ref-srt", [[4000, 6000]],
             {"partial": True, "beats": [dict(audit_row, status="failed")]}, ref),
        case("duplicate-id", [beat], "ref-srt", [[4000, 6000]],
             {"beats": [audit_row, dict(audit_row, start=15)]}, ref),
        case("damaged-audit-json", [beat], "ref-srt", [[4000, 6000]], '{"beats":[', ref),
        case("negative-origin", [beat], "ref-srt", [[4000, 6000]],
             {"beats": [dict(audit_row, start=-1)]}, ref),
        case("reversed-reference", [beat], "estimate", [[0, 2000]],
             reference=ref.replace("06,000", "03,000")),
        case("incomplete-audit", [beat], "ref-srt", [[4000, 6000]], {"beats": []}, ref),
        case("unrelated-reference", [beat], "estimate", [[0, 2000]],
             reference=ref.replace("看", "旧稿")),
    ]
    return cases


def check_track(name, srt, case):
    """Inspect emitted SRT timestamps independently of the producer's parser."""
    matches = list(RULER.finditer(srt))
    spans = [[ms(m.groups()[:4]), ms(m.groups()[4:])] for m in matches]
    positive = sum(a < b for a, b in spans)
    expected = case["expected_intervals"]
    if case["name"] == "bilingual-short-translation" and name in ("zh", "bilingual"):
        # Long Chinese text needs multiple cues, exactly covering the one narrated beat.
        # Each expected Chinese fragment must actually have display time.
        chinese = []
        for i, (match, span) in enumerate(zip(matches, spans)):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(srt)
            if span[0] < span[1]:
                chinese.extend(re.findall(r"[\u3400-\u9fff。]+", srt[match.end():end]))
        covered = ("".join(chinese) == LONG_LINE and len(spans) > 1
                   and [spans[0][0], spans[-1][1]] == expected[0]
                   and all(a[1] == b[0] for a, b in zip(spans, spans[1:])))
    else:
        covered = spans == expected
        if case["name"] == "reordered-beats":
            covered = covered and re.findall(r"^[听看]$", srt, re.M) == ["听", "看"]
    return {"cues": len(spans), "positive_cues": positive,
            "meets_contract": covered and positive == len(spans), "srt": srt}


def run(source, case):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "beats.json").write_text(json.dumps(case["manifest"], ensure_ascii=False))
        args = ["-m", "anytomanim.cli", "subtitles", "beats.json", "-o", "out"]
        if case["audit"] is not None:
            raw = case["audit"]
            (root / "scene.audit.json").write_text(raw if isinstance(raw, str) else json.dumps(raw))
            args += ["--audit", "scene.audit.json"]
        if case["reference"] is not None:
            (root / "reference.srt").write_text(case["reference"])
            args += ["--ref-srt", "reference.srt"]
        env = {"PATH": os.defpath, "PYTHONPATH": str(source / "src"),
               "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
        cli = subprocess.run([sys.executable, *args], cwd=root, env=env,
                             capture_output=True, text=True, timeout=20)
        tracks = {}
        for name in case["tracks"]:
            path = root / "out" / f"beats.{name}.srt"
            tracks[name] = check_track(name, path.read_text() if path.exists() else "", case)
        heard = re.search(r"^subtitle timing: (.+)$", cli.stderr, re.M)
        source_name = heard.group(1) if heard else None
        passed = (cli.returncode == 0 and source_name == case["expected_source"]
                  and all(track["meets_contract"] for track in tracks.values()))
        return {"case": case["name"], "args": args, "exit": cli.returncode,
                "stdout": cli.stdout, "stderr": cli.stderr, "timing": source_name,
                "tracks": tracks, "passed": passed}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    tree = args.tree.resolve()
    results = [run(tree, case) for case in fixtures()]
    files = ["src/anytomanim/subs.py", "src/anytomanim/caption_clock.py"]
    doc = {"python": platform.python_version(), "platform": [platform.system(), platform.machine()],
           "runner_sha256": sha(Path(__file__)), "source_sha256": {
               name: sha(tree / name) for name in files if (tree / name).exists()},
           "passed": sum(case["passed"] for case in results), "total": len(results),
           "results": results}
    args.output.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")
    print(f"{doc['passed']}/{doc['total']} cases passed -> {args.output}")


if __name__ == "__main__":
    main()
