---
name: vibe-knowledge-video
description: >-
  Plan, create, revise or review knowledge explainers, product demos,
  public-facing showcases and narrative animations, especially Remotion videos.
  Use for Vibe 知识大赏、科普短片、成果宣传片、剧情动画、分镜、审片、
  光影氛围、布光与明暗层次、动效不自然、同帧对照、只改某一镜或锁定成片后导出。
---

# Vibe 视频制作与修订 · v2.10

先读项目内适用的 `AGENTS.md` 和用户最新要求。区分新片、局部修订、只审不改、按已确认版交付。只审时给时码和证据。只改一处时从该处和相邻镜头开始，保留其他已确认内容。

## 先定观众，再选方法

| 任务 | 最先验证的问题 | 按需读 |
|---|---|---|
| 知识讲解、机制演示 | 观众能从哪一步看出原因？条件变了，结论还成立吗？ | [故事与图表](references/anti-ppt-motion-guide.md)中的故事引擎、先演后命名和选图 |
| 宣传、产品与成果 | 谁的哪件事发生了什么可验证的变化？陌生观众能否复述？ | [成果片分支 II-B](references/anti-ppt-motion-guide.md)、[受众首看](references/model-routing.md) |
| 剧情、角色或沉浸式体验 | 谁做了什么，谁因此回应？哪处细节让人想继续看、留下或出发？ | [动作、空间与连续性](references/continuity.md) |
| 光影设计、画面发平或开场复盘 | 第一眼看向哪里？主光、暗面和环境反光怎样引向下一处？ | [光影与氛围](references/lighting-atmosphere.md)，平面内容按信息层次查 |
| 局部修订、版本交付 | 相对哪版，哪一段、哪一层可改？如何证明其余内容保住了？ | [连续性诊断](references/continuity.md)、[复审与交付](references/model-routing.md) |

混合题材按镜头目的选。讲解用证据，邀请用回应，数据用同一把尺。不要为了套模板强加人物、技术术语、反转、配乐或固定片长。

## 执行顺序

1. **核对约定。** 从对话、附件和已有工程提取受众与意图、可用素材与授权、比例与帧率、声音、字幕、视觉和验收方式。辨明“参考气质”“指定照用”“只供评审”。仅问会改变结果而又无法查明的事项。把明确喜欢的细节、禁止改动、已确认版本和仍待确认的事项分开记录。
2. **排因果和时间。** 事实片在 `notes/sources.md` 分开实测、目标、示范与出处。新片可在 `notes/treatment.md` 写观众看前和看后的差别，再列四栏分镜。先看去掉解释层后能否读懂动作或变化，再加字幕和声音。音乐主导的片子先剪授权音频、重新测拍。现场声或已锁画面的片子以动作和原时间轴为准。光线影响叙事或可读性时，用[光影与氛围](references/lighting-atmosphere.md)核对切入、过渡退净和关键动作。选风格和转场时读[场景手法](references/tutorial-playbook.md)。
3. **先验证最难的一段。** 按项目约定做样片。常规知识片可先做开头约 10 秒。局部难点可取连续动作和前后接缝，用同一时刻的新旧全幅与局部对照。用户要求先看样片时，到此等确认。多处出现同类失真，先查共同的图层、运动或合成方式，再决定改几处。
4. **制作与质检。** 写 Remotion 时配合 `remotion-best-practices`。画面按帧可复现，动作、字幕和声画遵循同一时间基准。规格、可运行示例与脚本边界见[制作与检查](references/craft-guide.md)。在已安装的独立技能里，用技能目录下的脚本。工作台、参考音源和拟音库仅在项目实际提供时使用。
5. **交付与复审。** 按[五轨验收](references/model-routing.md)核实实片。先记观察，再对照意图。输出可用文件、实际查过的版本和范围、未验证项。保留确认版，预览与终版分开。按用户授权决定是否升规格。发布、对外发送或清理旧版另按授权处理。

## 工具速查

- [检查时间轴与媒体](scripts/track1_audit.py)按参数执行。字幕由表达式生成时，提供同版已展开的时间轴。
- [检查修订范围](scripts/check_revision.py)适合同尺寸、时间轴和音轨锁定的版本。以下从仓库根目录运行。例如 24 fps 片段中允许从 9.000 秒起改到 12.000 秒之前，零起点帧区间是 `[216,288)`，共 72 帧。`--allow` 可重复。要确认每个指定区间都交付了画面变化，加 `--require-each`。区间检查不能证明镜内只改了指定图层。表情、刚体和烧录字幕另做遮罩或同帧复核，外置字幕单独比对。

```sh
python skills/vibe-knowledge-video/scripts/check_revision.py approved.mp4 candidate.mp4 --allow 216:288
```

- [接触表](scripts/make_contact_sheet.py)定位关键帧。加 `--light-pairs` 对照同帧彩色与灰阶。动作连续性要看中间帧与正常速度。
- [多段混音](scripts/master_audio.py)、[测拍](scripts/analyze_beats.py)、[合成拟音](scripts/synth_sfx.py)按任务选择。参考链接或节拍表本身不提供音频使用权。
