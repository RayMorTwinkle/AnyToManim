<div align="center">
<img src="assets/logo.svg" alt="" width="88">

# AnyToManim

**用旁白给动画定时，让同一个物件接住下一句话。**

面向编码 Agent 和 Manim 作者的讲解视频工具箱 · Python 3.10+ · MIT

[中文交互展台](docs/index.html) · [观看中文宣传片](docs/media/promo.mp4) · [重放本轮评测](docs/evals/refactor-1126-report.md) · [English](README_en.md)
</div>

## 看一眼成片

讲梯度下降时，观众要追的是曲线上的那个点。下一句讲斜率，如果点、曲线和坐标轴一起消失，观众就得重新认图。下面两行来自仓库已有的同题影片。可以沿着黄点的轨迹看一次，再留意换拍时哪些对象还在。[历史影片对照页](docs/evals/round2/index.html)

![历史评测中的梯度下降画面，上排使用旧工具，下排加入了编排规范](assets/readme/gradient-before-after.png)

克隆后用浏览器打开 `docs/index.html` 即可操作交互展台和播放本地媒体。历史对照还收录了傅立叶级数和哈希表。每种配置在每个主题上只保留一支片，部分配置的模型思考强度也不同，适合逐镜找问题。关于这轮重构的结论和原始输出，见[字幕评测报告](docs/evals/refactor-1126-report.md)。

## 它怎样工作

| 创作时要决定什么 | 存在哪里 | 下一步怎样检查 |
| --- | --- | --- |
| 每一拍讲什么，屏幕上发生什么 | `beats.json` 的 `narration`、`visual`、可选双语 `subtitle` | 合成后回填实际音频文件和时长 |
| 哪些物件留下、变形或退场 | `storyboard.json`，用稳定的对象 ID 串起镜头 | 渲染前运行 `storyboard`，定位引用了不存在对象的节拍 |
| 动作怎样跟着这句旁白走 | Manim 场景用 `voiceover(beat="b02")` 取得实测时长 | 低清渲染后用 `preview` 查看逐拍画面、残留对象和时长 |
| 播放器该在哪一刻换字幕 | 渲染生成的 `<场景>.audit.json` | 用 `subtitles` 输出 SRT 或封装可切换字幕轨 |

宿主 Agent 写文案、分镜和场景代码。CLI 负责可独立重跑的工作。正式 TTS 可以生成不同的读法，因此场景复用已经量过的那份 WAV。完整的创作顺序和可执行的编排范例随 Python 包分发。[工作流](src/anytomanim/guides/WORKFLOW.md) · [编排指南](src/anytomanim/guides/ORCHESTRATION.md) · [动画范例](src/anytomanim/guides/recipes/README.md)

## 先跑一拍

下面的示例讲解在平方函数上做两次梯度下降。第一步只检查分镜，用 Python 3.10 或更新版本即可，在仓库根目录运行。

```bash
git clone https://github.com/RayMorTwinkle/AnyToManim.git
cd AnyToManim
PYTHONPATH=src python3 -m anytomanim.cli storyboard \
  examples/gradient-step/storyboard.json --beats examples/gradient-step/beats.json
# storyboard: ok (3 beats)
```

有 macOS 本机语音、FFmpeg/ffprobe 和 Manim 所需的原生依赖后，可以继续做出可播放的草稿。在同一终端运行以下命令。复制示例是为了方便 TTS 将实测时长写回节拍文件，并保留原始文案供对照。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
export ANYTOMANIM_TTS=draft
anytomanim doctor
demo_dir=$(mktemp -d)
cp -R examples/gradient-step/. "$demo_dir/"
cd "$demo_dir"
anytomanim tts --beats beats.json
movie=$(anytomanim render scenes/GradientStep.py --quality ql)
anytomanim preview "$movie"
anytomanim subtitles beats.json --mux "$movie" --mux-out gradient-step.mp4
```

打开生成的 `gradient-step.mp4`，在播放器的字幕菜单切换中英轨道。修改一句旁白后重新执行 TTS、渲染与字幕命令，未改动的旁白将复用缓存。切换正式语音时取消 `ANYTOMANIM_TTS` 并配置自己的语音服务。给 Agent 使用时，可直接交给它项目的 [Skill](skills/anytomanim/SKILL.md)，或执行 `anytomanim export-guides ./guides` 导出指南。

## 为什么要测字幕

旧版里，英文一词配上较长的中文译文，会生成起止时间相同的字幕。SRT 文件能写出，播放器却没有时间展示那些字。另一个入口接受显式指定的渲染审计，如果拿到中途失败的记录，也可能把不完整的时间信息传给下游。

用同一份脚本调用两版的 `subtitles`，固定案例中符合预期的数量从 **6/12 到 12/12**。长中文配一个英文字母的那一拍，六条双语字幕里有正时长的从 **1 条到 6 条**。其中仍有片段只显示 81 毫秒，是否读得完要另外验证。影片的美感和逐字口型同步属于另一个评测问题。[对照报告](docs/evals/refactor-1126-report.md) · [脚本和原始记录](docs/evals/artifacts/)

## 按需使用 CLI

| 要做的事 | 命令 |
| --- | --- |
| 检查环境、导出写作和分镜规范 | `doctor`、`export-guides` |
| 检查分镜的对象生命周期 | `storyboard` |
| 合成或复用逐拍旁白，量音频时长 | `tts`、`measure` |
| 渲染场景，检查逐拍画面与审计 | `render`、`preview` |
| 拼接成片、封字幕、混入可闪避的背景音乐 | `assemble`、`subtitles`、`bgm` |
| 检测停帧、静音、黑帧等，制作人工盲评材料 | `eval`、`blind` |
| 安排成对视觉评审、隔离运行评测、汇总结果 | `judge`、`bench`、`bench-report` |
| 通过内置参考驱动批量生成 | `run` |

查看 `anytomanim <命令> --help` 获取参数。跑本地测试可在激活虚拟环境后使用 `python -m unittest discover -s tests -v`。一些测试会实际调用渲染器、字体栈或系统媒体工具。

## 怎样解释评测

- **分镜检查**可以找出提前引用或被重复移除的对象。实际场景是否遵循分镜，要看渲染。
- **像素警告**适合找空白、冻结和疑似裁切，并排的小图也可能触发警告。字幕带、满版背景和刻意保留的静帧都值得人工复看。
- **视觉盲评**只提供抽帧给评审模型；听感、讲解准确性与镜头之间的运动仍需要人看片。历史隔离基准的 `bench` 依赖 macOS 的 `sandbox-exec`。

## 许可与致谢

RayMor 主导开发。渲染使用 Manim Community，动画编排受到 3Blue1Brown 启发。两者与本项目独立。代码采用 MIT 许可。[LICENSE](LICENSE)
