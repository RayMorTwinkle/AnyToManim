# 六条字幕，为什么只能看见最后一条？

2026-11-26 · AnyToManim 确定性字幕工具评测

把一段需要分行的中文旁白和英文译文 `A` 放在同一拍，备份版命令能成功退出，导出的双语 SRT 也有六条记录。但其中五条从开始到结束都是同一毫秒。我们修复了生成这些时码的代码，并把检查延伸到烧录后的像素。

| 同口径检查 | `backup1126` | `refactor/1126` | 计数单位 |
|---|---:|---:|---|
| 字幕 CLI 契约通过 | 6 / 12 | 12 / 12 | 预先定义的定向用例 |
| 短译文样例中有正显示时长的双语字幕 | 1 / 6 | 6 / 6 | 同一条双语 SRT 内的条目 |
| 烧录视频中匹配预期中文的采样点 | 1 / 6 | 6 / 6 | 另一段视频，六个半秒区间各取中点 |

CLI 回放记录包含输入生成脚本、完整命令参数、返回码、标准输出、标准错误与导出的原始 SRT。[回放脚本](artifacts/replay.py) · [备份版原始输出](artifacts/before.json) · [重构版原始输出](artifacts/after.json)

## 故障发生在两层

**第一层决定从哪里取时间。** 渲染审计把节拍 ID 与起点、音频实长关联起来。备份版用字典接收审计行，重复 ID 的最后一行会覆盖前一行。实验给 `b01` 写入了两个起点，程序采用后者的 15 秒，又对外报告 `audit`。同一组输入还有与旁白逐字匹配的参考 SRT，正确回退应采用其 4 秒起点。损坏的 JSON 则让备份版直接退出。[故障原始输出](artifacts/before.json)

**第二层决定每条译文能亮多久。** 备份版先把较短的语言拆到与较长语言一样多的片段，再用排序后第一个语言的片段长度分配时间。英文 `A` 无法拆为六个有内容的片段。前五个空串取得零时长，即使对应的中文都还有字。

新版将来源选择与时间分配收拢到可脱离 Manim 运行的模块。轨道生成按节拍遍历一次，各语言的分段同时供单语和双语轨复用。现有 `anytomanim subtitles` 参数和正常导出文件名继续可用。[时钟逻辑](../../src/anytomanim/caption_clock.py) · [轨道导出](../../src/anytomanim/subs.py)

- 完整审计优先。脚本中的节拍必须能按 ID 唯一定位，起点和终点必须有限，时段至少能落入一个 SRT 毫秒。审计容许场景和清单顺序不同。相邻节拍受帧量化影响时，上一拍最多延伸到下一拍起点。
- 审计标为部分渲染、有失败项或不能产生有效时间线时，工具说明具体原因，再试与旁白文本匹配的参考 SRT。参考 cue 必须沿叙述顺序向前。两种来源都不可用时，工具明确标记 `estimate`，沿用音频实长、预计时长和默认值的回退顺序。
- 双语轨用需要最多分段的语言决定分段数量。较短译文按顺序跨相邻时段保持显示。每条先占一个毫秒，剩余毫秒按主导轨的片段长度分配，最后一个边界恰好落在该拍末尾。
- 若整拍连每条一个毫秒都容不下，命令在写盘前报错，已有输出可以继续使用。各 SRT 经同目录的临时文件原子替换。测试还覆盖空白译文和跨拍倒序参考时间。[回归测试](../../tests/test_caption_clock.py)

## 十二个用例分别测了什么

| CLI 输入 | 应有行为 | 备份版 | 重构版 |
|---|---|---|---|
| 完整审计与参考 SRT 同时存在 | 采用审计 | 通过 | 通过 |
| 仅有完整匹配的参考 SRT | 采用参考时码 | 通过 | 通过 |
| 两种时间依据均未传入 | 标为估计 | 通过 | 通过 |
| 清单顺序与审计的播放顺序不同 | 按场景顺序输出正确文本 | 通过 | 通过 |
| 单字母译文配长中文 | 中文分段全部可见，首尾覆盖原始节拍 | 失败 | 通过 |
| 失败渲染留下部分审计 | 回退到参考 SRT | 失败 | 通过 |
| 审计含重复的目标 ID | 回退到参考 SRT | 失败 | 通过 |
| 审计文件的 JSON 截断 | 回退到参考 SRT | 失败 | 通过 |
| 审计含负起点 | 回退到参考 SRT | 失败 | 通过 |
| 参考 cue 终点早于起点 | 回退到估计 | 失败 | 通过 |
| 审计缺少当前节拍 | 回退到参考 SRT | 通过 | 通过 |
| 参考文本与旁白无关 | 回退到估计 | 通过 | 通过 |

这组输入刻意包含已知薄弱处和正常对照，样本分布由我们设定。12/12 只回答这组契约能否重放。它没有测线上故障率、渲染吞吐、逐字声画偏差或学习效果。审计与清单若恰好同 ID 且数值合法，来源选择仍不能仅凭这两份文件证明它们属于同一版视频。

## 烧进视频后，观众能看到什么

第二个实验在三秒黑色视频上依次显示六句中文，每句只有序号不同，共用一条极短英文译文。对照视频由独立手写的六条 SRT 按半秒换字。两路使用同一份 FFmpeg 9.0、相同字体与渲染样式。

在 0.25、0.75、1.25、1.75、2.25、2.75 秒解码亮度帧。取底部中文字所在区域，将亮度超过 160 的像素记为字形掩码，再与对照视频的六个掩码逐像素比较。仅在距离最近的序号唯一且等于预期时计为匹配。备份版六个中点都最接近“六”，新版依次最接近“一”到“六”。日志含全部距离和掩码摘要，可排查字体、压缩或比较规则的影响。这个合成样例验证的是可见字幕切换。[像素验证脚本](artifacts/burn_probe.py) · [旧版烧录结果](artifacts/burn-before.json) · [新版烧录结果](artifacts/burn-after.json)

## 同条件复现

基线提交为 `578583ce5e1868070cab1996dcf1c823e526366a`。通过 `git archive` 取出基线源码，两个版本各用独立进程、相同测试程序和临时输出目录执行。回放脚本在 macOS 15.3.1 arm64、CPython 3.12.13 上运行，不访问网络。JSON 记录被测源码和脚本的 SHA-256。以下命令从重构版仓库根目录运行。

```bash
base_dir=$(mktemp -d)
results_dir=$(mktemp -d)
git archive 578583ce5e1868070cab1996dcf1c823e526366a | tar -x -C "$base_dir"
python3.12 docs/evals/artifacts/replay.py "$base_dir" "$results_dir/before.json"
python3.12 docs/evals/artifacts/replay.py . "$results_dir/after.json"
```

烧录和全量测试使用同一 CPython 3.13.12 环境。macOS arm64 的实测依赖含 Manim 0.22.1、manim-voiceover 0.4.0。以下示例假定 FFmpeg、ffprobe、LaTeX、dvisvgm 和相应字体已可用。命令中的 Python 指已安装这些依赖的虚拟环境解释器。[Python 依赖快照](artifacts/requirements-macos-arm64.txt)

```bash
python -m pip install -r docs/evals/artifacts/requirements-macos-arm64.txt
ffmpeg_bin=$(python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')
python docs/evals/artifacts/burn_probe.py "$base_dir" "$ffmpeg_bin" "$results_dir/burn-before.json"
python docs/evals/artifacts/burn_probe.py . "$ffmpeg_bin" "$results_dir/burn-after.json"
python docs/evals/artifacts/run_tests.py "$base_dir" "$results_dir/tests-before.txt"
python docs/evals/artifacts/run_tests.py . "$results_dir/tests-after.txt"
```

机器环境有两项需要说明。系统 FFmpeg 与 Cairo 默认链接的 FreeType 2.15.0 缺少依赖，启动全测时为两边的测试进程指定了已有的 FreeType 2.14.3。原有 TinyTeX 缺少 `standalone`、`preview`、英文 Babel 和 `dvisvgm` 等组件，此次把组件补在临时目录，再让两边使用同一套 TeX 路径。两份原生 unittest 结果流记录每个测试的状态，分别为 133 项和 139 项全部通过；新版增加了六项回归。总耗时受系统缓存和并发任务影响。[备份版全测](artifacts/unittest-before.txt) · [重构版全测](artifacts/unittest-after.txt) · [全测入口](artifacts/run_tests.py)

## 面试中可以如何展开

**产品经理**可以从一次“导出成功”开始追问。这里进程退出码为零、文件非空、条目数也正确，观众还是错过五句。把验收条件写成“这一拍的每段中文都有正显示时间，且烧录后能在指定时刻看见”，就得到了可以共同复核的交付标准。若只能估计时间，向使用者暴露来源，便于决定是否重渲染。

**AI Agent 开发**可以画出工件交界。生成方负责旁白与译文，渲染方产生带 ID 的时间审计，导出方消费两者。相同文本或模型输出不能补回一次损坏渲染的时间。当程序能报告哪一份依据失效，上层 Agent 才能据此选择重新导出、重渲染或接受估计。按拍核验、一次性选取整条时间线，还避免把两种时钟在中途拼接。

**后训练与评测**可以解释如何发现评分捷径。只看“生成了六条”会给两个版本同分。检查有效时段能暴露结构性错误，再借独立对照视频核验像素，可以避免导出器和检查器共享相同的错误假设。若要形成训练或泛化结论，仍需独立留出的真实题目、多语种时长分布和人工可读性标注。本次没有训练模型或开展这些实验。

## SKIPPED_BLACKBOX

以下路径按文件保留，相关调用签名延续备份版本。全量测试沿用仓库内已有的本地桩。

| 范围 | 原样保留 |
|---|---|
| 命令入口、环境、模型和语音接入 | `src/anytomanim/cli.py`、`src/anytomanim/env.py`、`src/anytomanim/llm.py`、`src/anytomanim/tts.py`、`src/anytomanim/voices.py`、`src/anytomanim/voiceover.py` |
| 合成检查点与流水线调用 | `src/anytomanim/beats.py`、`src/anytomanim/pipeline.py` |
| 外部评测驱动、隔离与既有接入测试 | `src/anytomanim/bench.py`、`src/anytomanim/judge.py`、`bench/suite.json`、`tests/test_backend.py`、`tests/test_bench.py` |
| 历史对照素材 | `docs/evals/round2/`、`assets/readme/gradient-before-after.png` |
| 仓库外的私人语音配置、参考录音与凭据 | 宣传片的配音由用户指定的外部语音工具处理；开源工件仅使用成品旁白，私有配置和参考录音保留在仓库外。 |
