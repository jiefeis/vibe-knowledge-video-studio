# Vibe 视频制作工作台

[Vibe 视频技能 v2.10](skills/vibe-knowledge-video/SKILL.md) 包含分镜方法、Remotion 工作台、音频处理和可复验的交付检查。适合知识讲解、产品演示、成果宣传和叙事动画。已有成片也可以直接从修订开始。

## 按任务找入口

| 我想做什么 | 从这里开始 |
|---|---|
| 让观众看懂一个原理或结果 | [故事与图表](skills/vibe-knowledge-video/references/anti-ppt-motion-guide.md)中有四类叙事结构、成果片分支、图表选型和事实核查 |
| 让动作自然、画面有空间感 | [动作与连续性](skills/vibe-knowledge-video/references/continuity.md)从支点、遮挡、视线、风和运动模糊查到声画衔接 |
| 设计光影或复盘开场 | [光影与氛围](skills/vibe-knowledge-video/references/lighting-atmosphere.md)从观众第一眼反查主次、材质和空间，用 `--light-pairs` 对照同帧彩色与灰阶 |
| 选风格、测拍或混音 | [场景手法](skills/vibe-knowledge-video/references/tutorial-playbook.md)和[制作与检查](skills/vibe-knowledge-video/references/craft-guide.md)提供可选路径和配置示例 |
| 交给未参与制作的人复核 | [五轨验收 v2.4](skills/vibe-knowledge-video/references/model-routing.md)区分工程检查、视觉事实、动态声画、故事逻辑和目标观众首看 |
| 确认改动没有波及已通过的内容 | [修订对照](skills/vibe-knowledge-video/scripts/check_revision.py)核对画面、时间戳、色彩标记与解码音频 |

## 跑通项目

需要 Python 3.10+、Node.js、npm，以及 PATH 中可用的 FFmpeg 和 FFprobe。使用支持 `ebur128`、`framehash` 和 `-enc_time_base:v demux` 的 FFmpeg。回归测试使用 FFV1 和 libx264 编码器。接触表另需 Pillow 和支持 `-/filter:v` 的 FFmpeg。依赖版本由 `studio/package-lock.json` 锁定。Windows PowerShell 如限制脚本，使用 `npm.cmd`、`npx.cmd`。

从仓库根目录执行。测试只使用临时样本与仓库内的合成拟音。

```sh
cd studio
npm ci
cd ..
python skills/vibe-knowledge-video/scripts/test_scripts.py
python skills/vibe-knowledge-video/scripts/track1_audit.py --studio studio --episode-src studio/src
```

自带的 `SmokeTest` 用匀速描线演示图形，没有独立的 `CAPTIONS` 表。这里出现线性插值 `REVIEW` 和字幕 `SKIP` 是预期结果。制作实际剧集时，将 `--episode-src` 指向那一集的源码目录。自动检查只覆盖所选项目，不能代替独立看片。

在 `studio/` 运行 `npx remotion studio` 预览，或运行 `npx remotion render SmokeTest out/smoke-test.mp4` 导出测试片。编写组件可配合 [Remotion 官方技能](https://github.com/remotion-dev/skills/tree/a3f4098a2afd0e13f6a6f8c8760e275f75457ea9/skills/remotion-best-practices)。

## 只改一段怎样验

以下为同一时间轴的两版素材。只放开第 120 至 167 帧，帧号从零开始。输出列出所有变化的区间。区间外像素或锁定音频有变，命令返回非零状态。

```sh
python skills/vibe-knowledge-video/scripts/check_revision.py episodes/demo/before.mp4 episodes/demo/after.mp4 --allow 120:168
```

重编码本身可能引入差异。先在无损中间片检查，再用交付版看同速全幅和接缝。要核实区间内哪些图层变了，还需看局部和遮罩。详见[示例、工具范围与复审](skills/vibe-knowledge-video/references/craft-guide.md)。

## 素材放在哪里

- `episodes/<ep-slug>/` 存本地素材、版本和审片记录，`studio/out/` 存工作台导出。提交前核对文件清单。
- [配乐目录](assets/bgm/CATALOG.md)收录八组节拍数据和来源说明。录音需另行准备并核实使用权。不同剪辑和帧率应重新测拍。现场声或静音作品可跳过配乐。
- [拟音库](assets/sfx/)有 11 个合成 WAV。复制到 `studio/public/audio/sfx/` 后可用 `staticFile()` 引用。`SmokeTest` 直接读取仓库样例。
- `docs/` 是早期交互图解，包含当时的席位、风格和数字示例。当前约定以 [AGENTS.md](AGENTS.md) 和技能手册为准。
