<div align="center">
  <img src="assets/logo.svg" alt="AnyToManim 标志" width="88">

  # AnyToManim

  **让旁白带着动画走，让每一个想法都值得被看见。**

  面向编码 Agent 和 Manim 创作者的讲解视频工具箱

  [![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](pyproject.toml)
  [![Manim Community](https://img.shields.io/badge/Manim-Community-7C3AED?style=for-the-badge)](https://www.manim.community/)
  [![License MIT](https://img.shields.io/badge/License-MIT-22C55E?style=for-the-badge)](LICENSE)
  [![在线体验](https://img.shields.io/badge/GitHub_Pages-在线体验-0891B2?style=for-the-badge&logo=github&logoColor=white)](https://raymortwinkle.github.io/AnyToManim/)
  [![中文宣传片](https://img.shields.io/badge/▶-中文宣传片-F97316?style=for-the-badge)](https://raymortwinkle.github.io/AnyToManim/media/promo.mp4)
  [![GitHub stars](https://img.shields.io/github/stars/RayMorTwinkle/AnyToManim?style=for-the-badge&logo=github&label=Star&color=EAB308)](https://github.com/RayMorTwinkle/AnyToManim)

  [✨ 在线交互体验站](https://raymortwinkle.github.io/AnyToManim/) · [🎬 观看中文宣传片](https://raymortwinkle.github.io/AnyToManim/media/promo.mp4) · [🚀 3 分钟上手](#quickstart) · [📊 实测对比](#results) · [🏗️ 核心架构](#architecture)

  [English](README_en.md)
</div>

<div align="center">
  <a href="https://raymortwinkle.github.io/AnyToManim/media/promo.mp4"><img src="docs/media/showcase-1.png" alt="AnyToManim 中文宣传片封面，点击观看" width="100%"></a>
  <p><strong>▶ 点击封面，观看中文宣传片</strong> · <a href="https://raymortwinkle.github.io/AnyToManim/">进入交互体验站 ↗</a></p>
</div>

<table>
  <tr>
    <td align="center"><img src="docs/media/showcase-2.png" alt="分镜示意：追踪曲线、标记点和位移箭头的去向" width="100%"><br><strong>🎬 下一拍，谁留下？</strong><br>用分镜追踪物件，让讲解连贯起来。</td>
    <td align="center"><img src="docs/media/showcase-3.png" alt="AnyToManim 宣传片中的参数曲面视觉画面" width="100%"><br><strong>✨ 从一句话开始</strong><br>把想讲的内容，做成跟得上的动画。</td>
  </tr>
</table>

<details>
<summary>🎥 在支持 HTML 视频的环境中播放</summary>
<br>
<video controls width="100%" poster="docs/media/showcase-1.png">
  <source src="https://raymortwinkle.github.io/AnyToManim/media/promo.mp4" type="video/mp4">
  你的环境不支持内嵌视频，请使用下方链接观看。
</video>
<p>GitHub README 可能不显示视频播放器，可<a href="https://raymortwinkle.github.io/AnyToManim/media/promo.mp4">直接观看宣传片</a>，或前往<a href="https://raymortwinkle.github.io/AnyToManim/">在线体验站</a>。</p>
</details>

## 💡 为什么做它？

你是不是也遇到过：讲到一半，旁白还没说完，画面已经切走；好不容易认清的曲线和小点，下一句话又消失了？🎙️

**AnyToManim 帮你把讲解拆成一拍一拍**：先写旁白和分镜，量出真实语音时长，再让 Manim 动画跟着它走。物件该留下、变形还是退场，都可以提前规划，让观众更容易跟上你的思路。👀

## ✨ 核心亮点

- 🎙️ **旁白先行**：先合成并测量每一拍的音频，再用实测时长安排动画；修改旁白后，未改动的语音可以复用缓存。
- 🧩 **分镜有记忆**：用稳定的对象 ID 描述物件的保留、变形和退场；渲染前检查对象生命周期，减少换拍时的断裂。
- 🤝 **为 Agent 准备，也让人看得懂**：宿主 Agent 负责文案、分镜和场景代码，CLI 负责可独立运行的合成、渲染和检查；创作过程可查看、修改、重跑。
- 🔍 **看见问题再修改**：逐拍预览图和渲染审计帮助发现残留、重叠或时长问题；视频检查还能提示停帧、静音和黑帧等线索。
- 🌏 **字幕和成片一起交付**：支持生成中英及双语 SRT、封装可切换字幕轨，还能拼接场景、混入背景音乐。

<a name="architecture"></a>
## 🏗️ 工作原理

创意由人或宿主 Agent 完成，工具负责把每一步变成可检查的工件。它是一套工作流，不是输入一句话就自动保证成片质量的黑盒。

```mermaid
flowchart LR
    A["💡 主题 / 素材"] --> B["✍️ 宿主 Agent 或作者<br/>旁白 beats + 对象分镜"]
    B --> C["🧩 storyboard<br/>检查对象生命周期"]
    C --> D["🎙️ TTS<br/>逐拍合成并测量时长"]
    D --> E["🎨 Manim 场景代码<br/>按实测语音安排动画"]
    E --> F["🎬 render<br/>视频 + 时间审计"]
    F --> G["🔍 preview<br/>检查画面并迭代"]
    G -->|"修改后重渲染"| E
    G --> H["📦 字幕 / 拼接 / 背景音乐<br/>交付成片"]
```

字幕优先使用渲染审计时间；没有可用审计或匹配的参考 SRT 时会退回估计时间，并可能产生偏差。[查看完整工作流](src/anytomanim/guides/WORKFLOW.md) · [Agent Skill](skills/anytomanim/SKILL.md)

<a name="results"></a>
## 📊 实测改善：让字幕真的有时间出现

一段长中文配一个英文单字母时，旧版虽然导出了六条双语字幕，其中五条的起止时间却相同。下面是 **2026-11-26 字幕工具定向评测**的同口径对照：

| 检查项目 | Before · 备份版 | After · 重构版 |
| --- | ---: | ---: |
| 字幕 CLI 契约用例通过 | 6 / 12 | **12 / 12** |
| 短译文样例中有正显示时长的双语字幕 | 1 / 6 | **6 / 6** |
| 烧录视频中匹配预期中文的采样点 | 1 / 6 | **6 / 6** |

<details>
<summary>📎 看懂数字：测试口径与边界</summary>

- 12 个 CLI 用例包含预先设定的正常对照和已知薄弱场景；12/12 只说明这组契约通过，不代表线上故障率或整体性能。
- 正时长统计来自同一条双语 SRT；烧录测试使用另一段三秒合成视频，在六个半秒区间各取一个中点，与独立对照画面的中文字形掩码比较。
- 正时长不等于足够读完：报告中的短译文样例仍有一段仅显示 81 毫秒。影片美感、听感、逐字声画同步和学习效果不在这组结论内。
- 基线为 `backup1126`，对照为 `refactor/1126`；复现环境、脚本和原始记录见[完整评测报告](docs/evals/refactor-1126-report.md)。

</details>

<a name="quickstart"></a>
## 🚀 3 分钟本地跑起来

先用 Python 3.10+ 跑一遍自带的梯度下降分镜检查，无需安装 Manim 或配置语音服务：

```bash
git clone https://github.com/RayMorTwinkle/AnyToManim.git
cd AnyToManim
PYTHONPATH=src python3 -m anytomanim.cli storyboard \
  examples/gradient-step/storyboard.json --beats examples/gradient-step/beats.json
# storyboard: ok (3 beats)
```

想继续生成可播放的草稿？下面以 **macOS 本地语音**为例，需要先准备 FFmpeg/ffprobe 和 Manim 所需的原生依赖（包括 LaTeX、字体等）；依赖安装和渲染耗时不计入上面的快速检查。`doctor` 会提示缺少的工具。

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

打开生成的 `gradient-step.mp4`，在播放器的字幕菜单中切换中英文。草稿语音使用 macOS 的本地语音；正式语音需要取消草稿模式并配置语音服务。更多命令可运行 `anytomanim --help` 查看。

## 📚 延伸阅读 & 许可

- ✨ [在线交互体验站](https://raymortwinkle.github.io/AnyToManim/) · 🎬 [中文宣传片](https://raymortwinkle.github.io/AnyToManim/media/promo.mp4) · [历史影片对照](docs/evals/round2/index.html)
- 📊 [字幕评测报告与复现方法](docs/evals/refactor-1126-report.md) · [评测脚本与原始记录](docs/evals/artifacts/)
- 🛠️ [创作工作流](src/anytomanim/guides/WORKFLOW.md) · [分镜编排指南](src/anytomanim/guides/ORCHESTRATION.md) · [动画范例](src/anytomanim/guides/recipes/README.md)
- 👋 [Ray 的个人主页](https://raymor.top) · 📄 [MIT License](LICENSE)

<div align="center">
  <p>如果它帮你把一个想法讲清楚了，欢迎给项目一个 ⭐ Star。</p>
  <p>由 RayMor 主导开发 · 使用 Manim Community · 动画编排受到 3Blue1Brown 启发</p>
</div>
