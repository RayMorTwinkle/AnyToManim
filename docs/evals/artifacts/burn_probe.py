"""Compare six burned subtitle midpoints to independently timed reference glyphs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path)
    parser.add_argument("ffmpeg", type=Path, help="FFmpeg with libass")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    ff = str(args.ffmpeg.resolve())
    src = args.tree.resolve() / "src"
    lines = [f"这一拍展示第{n}个采样点的位置变化。" for n in "一二三四五六"]
    text = "".join(lines)
    doc = {"language": "zh", "beats": [{"id": "b01", "narration": text, "audio_seconds": 3,
                                        "subtitle": {"zh": text, "en": "A"}}]}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "beats.json").write_text(json.dumps(doc, ensure_ascii=False))
        (root / "scene.audit.json").write_text(json.dumps({
            "beats": [{"beat": "b01", "start": 0, "audio_seconds": 3}]}))
        create = ["-v", "error", "-f", "lavfi", "-i", "color=black:s=640x360:r=30:d=3",
                  "-c:v", "libx264", "-pix_fmt", "yuv420p", "black.mp4"]
        subprocess.run([ff, *create], cwd=root, check=True)
        cmd = ["-m", "anytomanim.cli", "subtitles", "beats.json", "--audit", "scene.audit.json",
               "--burn", "black.mp4", "--burn-out", "result.mp4"]
        env = {"PATH": os.defpath, "PYTHONPATH": str(src), "IMAGEIO_FFMPEG_EXE": ff,
               "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
        cli = subprocess.run([sys.executable, *cmd], env=env, cwd=root, check=True,
                             text=True, capture_output=True)
        # An independent oracle uses fixed half-second slots and explicit bilingual
        # text. It bypasses the product's clock, cue fitting, and SRT writer.
        stamps = ["00:00:00,000", "00:00:00,500", "00:00:01,000", "00:00:01,500",
                  "00:00:02,000", "00:00:02,500", "00:00:03,000"]
        reference = "\n".join(f"{i + 1}\n{stamps[i]} --> {stamps[i+1]}\nA\n{line}\n"
                              for i, line in enumerate(lines))
        (root / "reference.srt").write_text(reference, encoding="utf-8")
        style = ("FontName=Hiragino Sans GB,FontSize=14,PlayResX=512,PlayResY=288,"
                 "MarginL=24,MarginR=24,MarginV=8,OutlineColour=&H80000000,"
                 "BorderStyle=1,Outline=1,Shadow=0")
        oracle = ["-v", "error", "-i", "black.mp4", "-vf",
                  f"subtitles=reference.srt:force_style='{style}'", "reference.mp4"]
        subprocess.run([ff, *oracle], cwd=root, check=True)

        def masks(movie):
            out = []
            for i in range(6):
                t = i / 2 + 0.25
                decode = ["-v", "error", "-ss", str(t), "-i", movie, "-frames:v", "1",
                          "-vf", "format=gray", "-f", "rawvideo", "pipe:1"]
                gray = subprocess.run([ff, *decode], cwd=root, capture_output=True, check=True).stdout
                if len(gray) != 640 * 360:
                    raise ValueError(f"incomplete frame at {t}s")
                # The bottom band contains the changing Chinese glyphs on black.
                out.append(bytes(pixel > 160 for pixel in gray[326 * 640:]))
            return out

        templates = masks("reference.mp4")
        if not all(any(mask) for mask in templates) or len(set(templates)) != len(lines):
            raise RuntimeError("the reference font did not produce six distinct labels")
        samples = []
        for i, actual in enumerate(masks("result.mp4")):
            distances = [sum(a != b for a, b in zip(actual, template)) for template in templates]
            best = min(distances)
            nearest = [key + 1 for key, distance in enumerate(distances) if distance == best]
            samples.append({"t": i / 2 + 0.25, "ink_pixels": sum(actual),
                            "mask_sha256": hashlib.sha256(actual).hexdigest(),
                            "pixel_distances": distances, "nearest_labels": nearest,
                            "matches_expected": nearest == [i + 1]})
        result = {"platform": [platform.system(), platform.machine()],
                  "python": platform.python_version(),
                  "ffmpeg": subprocess.check_output([ff, "-version"], text=True).splitlines()[0],
                  "ffmpeg_sha256": hashlib.sha256(args.ffmpeg.read_bytes()).hexdigest(),
                  "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  "input": doc, "create": create, "cli": cmd, "stdout": cli.stdout,
                  "stderr": cli.stderr, "bilingual_srt": (
                      root / "subs/beats.bilingual.srt").read_text(),
                  "reference_srt": reference, "oracle": oracle, "samples": samples,
                  "correct_midpoints": sum(s["matches_expected"] for s in samples),
                  "unique_masks": len({s["mask_sha256"] for s in samples})}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"{result['unique_masks']} distinct masks among {len(samples)} midpoints")


if __name__ == "__main__":
    main()
