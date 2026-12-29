# 制作与检查

以下命令在仓库根目录执行。新项目先读约定，片长、比例、审片精度和音频目标以当期交付为准。示例路径换成自己的文件。`[a,b)` 从第 a 帧到第 b 帧之前，首帧为 0。

## 1. 创作前核对

- 开头观众想知道什么，能跟住哪件东西，结尾哪处证据或回应能让他改变看法？写清观众、用途和一个能被检查的变化。故事和图表见[故事与表达](anti-ppt-motion-guide.md)。
- 对数据、年份、人名和因果结论，在 `notes/sources.md` 记下出处、原始位置、日期、单位、分母、时间窗和可公开范围。把基线、实测、估算或目标、课堂示范分开。群人数无法直接推出参训人数。只核与任务相关且获准读取的转发、附件和内嵌图，未能查证就标未知或删去。
- 真实截图保留有用上下文，优先 `objectFit: 'contain'`。需要取局部就交代范围。敏感信息先可靠移除，勿把轻度失焦当作匿名化。展示前后变化要能证明是同一对象。片尾或配套说明列实际引用和授权信息。
- 新知识片可从 1920×1080、30 fps、无配音中文短片起步。宣传片时长随受众任务，竖屏构图按发布端检查。试片选能验证方法的一段。升到更高规格前，核对本项目需要的确认。

## 2. 字幕与镜头

1. 常规中文字幕可先试每条 15 个字以内、3 秒、1080p 下约 40 px。短对白、标签和双语字幕另定。以原速读完后是否来得及看懂动作为准。高亮分段合并计数，标点和数字也占空间。字数不能代替像素测量。
2. 按平台实测水印和按钮占区。复杂底图可加深衬底或换位。字幕、编号和标记放在镜头变换及运动模糊之后。检查进入、退出和共现期，连标点和底条也查。保留揭晓后的净画时间。
3. 图表首次变化的约 0.2 秒可取 `F + ceil(0.2 × fps) − 1` 抽验。30 fps 即 F+5。检查第一眼的差别、单位与同尺口径。选首帧、接触前后、转场中点和最密字幕生成带帧号接触表。
   对比明暗可加 `--light-pairs`，见[光影复盘](lighting-atmosphere.md)。切入首帧可能还有转场，须另看过渡之后。
4. Remotion 由帧号驱动。运动可用 `spring()` 或带缓动的 `interpolate()`，明确线性时钟和匀速读数可保留。拒绝非确定性计时。SVG 描线同时声明 `pathLength={1}`、`strokeDasharray="1 1"` 和 `strokeDashoffset={1 - progress}`。虚线用裁切层展开。动层离开后复查旧底。更多方法见[连续性](continuity.md)。

## 3. 选对音频路径

- **现场声、解说或已锁音轨**按原时间轴对齐。实击跟接触，先听环境和混音，再决定是否让下一场底声提前。找不到指定音乐时说明现状，不把参考链接、节拍文件或临时配乐当作原声。静音交付无需测拍。
- **以音乐为主**先听实际获准使用的录音。试听候选接缝两侧，结合 RMS 窗口和每 0.1 秒的分段值检查尾音、鼓点与音色。剪好后重新测拍，再锁 `timeline.ts`。起伏不足才分段，避免自动给每次变化配重击。多音轨时核实所选音轨，以下工具读取第一条音轨。
- **混音**可从 50–90 ms 等功率交叉淡化试起。实击被盖住时，先轻压背景再回升。短片母带默认目标 −14 LUFS（容差 1.5 LU），WAV 真峰值上限默认 −1.6 dBTP。最终 AAC 重测，默认上限 −1 dBTP。安静段、短促音效和片尾淡出还要单听，不能靠全片均值判断。

可选 `episodes/demo/audio.json` 如下。路径相对于该 JSON，假定有至少 12 秒的授权音源。段落按输出时间排序，`crossfade_sec` 属于后段，拼接需给两边留足采样。单段偏移检查只是局部相关性检测。素材太短、静音或无判别力会跳过。它不校正任意容器延迟。

```json
{
  "source_bgm": "source.wav", "fps": 30, "duration_sec": 6,
  "segments": [
    {"src_start_sec": 0, "out_start_sec": 0, "duration_sec": 3},
    {"src_start_sec": 8, "out_start_sec": 3, "duration_sec": 3, "crossfade_sec": 0.07}
  ],
  "ducks": [{"start_sec": 3, "end_sec": 3.25, "depth_db": -3}],
  "sfx": [{"file": "../../assets/sfx/wood_tap.wav", "frame": 90, "volume": 0.35}]
}
```

```sh
python skills/vibe-knowledge-video/scripts/master_audio.py --audit-points episodes/demo/source.wav --times 3,8 --window 2
python skills/vibe-knowledge-video/scripts/master_audio.py --spec episodes/demo/audio.json --out-bgm episodes/demo/bed.wav --out-mix episodes/demo/mix.wav --reanalyze-beats episodes/demo/bed.beats.json
```

只用可信配置。输出路径分开，保留源文件和上轮版本。无稳定脉冲时去掉 `--reanalyze-beats`，按事件手工标记。如工作台混音失败，可先用 `--muted` 导出，再用 FFmpeg 从视频取画面、从混音取声音，复听首尾及关键接触点。

## 4. 可运行的质检

[track1_audit.py](../scripts/track1_audit.py) 按选择执行。`--studio` 只用本地安装的 TypeScript。`--episode-src` 检查子目录 TS/TSX 的常见非确定性调用、SVG 遗漏和字符串或 JSX 中的禁词。线性插值列为人工复核。它读取语法树，不执行剧集代码。直接写在 JSX 内联样式和样式表里的计时动画会阻断检查。教程里展示的代码示例可保留，动态样式和无法判断用途的字符串需人工复查。别名、动态拼字、实拍图中的文字和实际显示时点仍要看画面。

时间轴可在 `timeline.ts` 声明同名常量数组。含计算表达式时，由可信工程在渲染时导出同版 JSON，用 `--timeline-json` 传入。`TRANSITION_WINDOWS` 只列确实不能压字的窗口。`T3_CONCEPTS` 用于先演后名。同时提供源码与 JSON 时，JSON 要带上顶层 `timeline.ts` 已直接声明的这些表，避免只导出字幕后失去转场与命名检查。未声明的可选表可省略。确认为空的表写 `[]`，例如 `CAPTIONS: []`。

```json
{
  "fps": 24,
  "CAPTIONS": [
    {"from": 0, "to": 72, "text": "换一种路面再试"},
    {"from": 78, "to": 150, "segments": [{"text":"这就是"}, {"text":"摩擦力"}]}
  ],
  "TRANSITION_WINDOWS": [[72,78]],
  "T3_CONCEPTS": [{"term":"摩擦力", "evidenceFrame":61, "firstNamedFrame":78}]
}
```

源码与视频合验时，时间轴应是该输出版本的相对帧号。仅一段试片时先裁出匹配的时间轴，或将全片时间轴与试片规格分别检查。

额外 `--t3-spec` 文件是规则数组，也支持 `evidence_frame`、`first_named_frame`、`tokens`（同义词）与 `forbidden_files`（命名前禁止出现该词的文件名或相对路径）。首次命名必须晚于证据。核对正片，确认实际首次出现和声明一致。上例存为 `episodes/demo/timeline.json`。

```sh
python skills/vibe-knowledge-video/scripts/track1_audit.py --timeline-json episodes/demo/timeline.json --fps 24 --min-seconds 3 --max-chars 15
python skills/vibe-knowledge-video/scripts/track1_audit.py --video episodes/demo/preview.mp4 --width 1080 --height 1920 --fps 24 --expected-frames 150 --audio reference
python skills/vibe-knowledge-video/scripts/make_contact_sheet.py episodes/demo/preview.mp4 --frames 0,60,61,62,72,77,78,149 --cols 4 --guides --out episodes/demo/stills.png
```

`--video` 检查 H.264、显示尺寸和实际解码帧数。`--fps` 以文件报告的帧率核对，分数可写 `30000/1001`。`--expected-frames` 要求精确相等。带声默认 48 kHz 双声道 AAC。`--audio master` 执行默认响度门槛，`reference` 只测量电平，`silent` 要求没有音轨。工具不能代替实速观看、逐点同步和真机测试。

## 5. 锁定范围与交付

只准改动部分画面时，在分辨率、时间轴和声音应一致的两个短片上运行 [check_revision.py](../scripts/check_revision.py)。例如仅允许第 24 到 47 帧和第 96 到 119 帧变化。

```sh
python skills/vibe-knowledge-video/scripts/check_revision.py episodes/demo/before.mp4 episodes/demo/after.mp4 --allow 24:48 --allow 96:120 --require-each
```

`--allow` 限制可改范围。某段完全没有画面变化时，默认标为 `REVIEW`。上例加了 `--require-each`，要求两个区间各有至少一帧变化，任一段原样沿用就会报错。用互不重叠的范围列出不同镜头。重编码也能引起像素变化，仍需核对改动内容和首尾接缝。内嵌和外置字幕轨另查文件与时码，烧录字幕在允许变动的帧内仍须目检。工具比较第一路画面的解码像素、时间戳、帧时长、常见色彩标记与最多一路音频的解码 PCM。无需解码音频的场景可给两份都无声的底片。严格比较在无关区域被重新压缩时也会报差，不能据此断言表演变了。不同景别、时长、升规格或重新混音时，按共同事件做同帧对照，另查授权变动的部分。最后按[审片流程](model-routing.md)验收实际交付文件。
