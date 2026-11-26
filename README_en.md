<div align="center">
<img src="assets/logo.svg" alt="" width="88">

# AnyToManim

**Time the animation to the recorded line. Keep the object on screen for the next one.**

[简体中文](README.md) · [Interactive showcase (Chinese)](docs/index.html) · [Watch the film](docs/media/promo.mp4) · [MIT](LICENSE)
</div>

AnyToManim gives a coding agent a workflow for making narrated Manim animations. The agent writes the explanation and the scene. A local CLI validates the storyboard, measures each recording, renders the scene, inspects frames, and exports subtitles. The example follows the same point along a loss curve through two gradient updates. [Runnable example](examples/gradient-step)

## Try the storyboard check

From a checkout with Python 3.10 or later, run:

```bash
PYTHONPATH=src python3 -m anytomanim.cli storyboard \
  examples/gradient-step/storyboard.json --beats examples/gradient-step/beats.json
# storyboard: ok (3 beats)
```

For a full render, install the system dependencies for Manim, FFmpeg and ffprobe. Inside a virtual environment, install the package with `python -m pip install -e .`. Run `anytomanim doctor` to see which local components are available. The Chinese README includes the complete shell sequence using the built-in macOS draft voice. To write your own scene, run `anytomanim export-guides ./guides`. [Quick start](README.md#先跑一拍) · [Agent skill](skills/anytomanim/SKILL.md) · [Workflow](src/anytomanim/guides/WORKFLOW.md)

## What passes between steps

- **Beat sheet.** Each beat names its narration and visual intent. Synthesis records the path and measured duration of the WAV. The scene replays that recording by beat ID.
- **Storyboard.** Object IDs track what stays, moves, changes or leaves. The checker can catch a reference to an object that has already left the stage. The recipes illustrate how to translate these decisions into scene code. [Recipes](src/anytomanim/guides/recipes/README.md)
- **Rendered audit.** The scene records beat boundaries and visible objects. The preview combines these records with sampled frames for a human or agent to review. Static or small-content warnings need context.
- **Caption tracks.** Subtitle export consults the rendered audit, a text-matched reference SRT, or an explicitly reported estimate. Each bilingual cue uses a shared time window and can keep a short translation visible as the other language advances.

## What the regression actually measures

One fixture pairs the English letter “A” with Chinese text that needs six cues. The backup wrote every character and exited successfully, yet five cues had identical start and end timestamps. The refactor gives each of the six a positive duration. Some still last only 81 milliseconds, so reading speed and translation quality need separate review.

The same public CLI replay met the expected behavior in **6 of 12 targeted cases before, 12 of 12 after**. Outputs include the actual SRT, clock source and process status. These were selected boundary cases. Historical gradient descent, Fourier series and hash table videos serve a different purpose: follow a persistent object across a cut and see where continuity breaks. The historical arms also differed in reasoning effort and have one video per topic and configuration. [Regression report (Chinese)](docs/evals/refactor-1126-report.md) · [Runner and raw outputs](docs/evals/artifacts/) · [Historical film comparison](docs/evals/round2/index.html)

## Tools

| Stage | CLI commands |
| --- | --- |
| Setup and planning | `doctor`, `export-guides`, `storyboard` |
| Narration | `tts`, `measure` |
| Rendering and review | `render`, `preview`, `eval` |
| Post-production | `assemble`, `subtitles`, `bgm` |
| Evaluation and batch runs | `blind`, `judge`, `bench`, `bench-report`, `run` |

Use `anytomanim <command> --help` for arguments. The isolated benchmark relies on macOS Seatbelt. Pairwise model reviews use sampled images and cannot evaluate narration audio. For a local development check, run `python -m unittest discover -s tests -v` in the installed environment.

Led by RayMor. The animation vocabulary draws inspiration from 3Blue1Brown, and rendering uses Manim Community. This independent project includes neither third-party footage nor voice samples. [License](LICENSE)
