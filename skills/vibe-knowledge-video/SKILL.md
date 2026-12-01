---
name: vibe-knowledge-video
description: >-
  Use this skill whenever the user asks to create a knowledge explainer video,
  "Vibe 知识大赏" style video, Remotion animated science/history/concept video,
  or says "我要做视频 / 帮我做一条视频". Enforces a mandatory item-by-item intake
  confirmation gate (explicitly asking for every missing item before coding),
  fact-checking, anti-template treatment, beat-synced timeline locking,
  procedural SFX synthesis, museum-grade visual craft, and a 10-second
  pilot-first Remotion production workflow.
---

# Vibe 知识大赏视频制作技能（v2.7）

在当前项目中制作知识短片。开拍前阅读项目 `AGENTS.md`、`assets/bgm/CATALOG.md` 和以下手册。写 Remotion 代码时配合 `remotion-best-practices`。

- [故事与表达](./references/anti-ppt-motion-guide.md)涵盖故事引擎 I–IV、3 零件世界、术语分流、9 类图表和四栏故事板。
- [参考与场景选择](./references/tutorial-playbook.md)收录三个标杆和皮肤、角标、字幕色、配乐与拟音的唯一选择矩阵。
- [制作质量红线](./references/craft-guide.md)定义规格、字幕、图表抽验、声音母带与片尾文献。
- [VIDEO-ROUTING v2.1](./references/model-routing.md)定义开拍前红队审稿、试片和终片的四轨验收。

## 铁律 0 · 开拍前逐项确认

每次新片先逐项核对。把缺少的必填内容一次要齐，明确告知用户「这 5 项已默认锁好，想改哪项提一句即可」。确认时记下本期所选的故事引擎 I–IV、皮肤和角标方案、配乐策略。

| # | 确认项 | 本期核对 |
|---:|---|---|
| 1 | **选题与核心问题** | 必填。用选题三问帮助用户明确 3 秒钩子、贯穿道具和后段反转。 |
| 2 | **知识素材与分镜线索** | 必填。核对现有文案、案例或数据，缺资料时取得先联网查证和起草分镜的授权。 |
| 3 | **视频规格与比例** | 默认 Remotion 16:9 横屏，规格见[制作质量红线](./references/craft-guide.md)。 |
| 4 | **配乐与卡点** | 默认 `bgm-02` 单曲实测重拍。按[场景选择矩阵](./references/tutorial-playbook.md)记下能量分段或换曲、变速策略，校准口径见[制作质量红线](./references/craft-guide.md)。 |
| 5 | **字幕与拟音** | 默认不配音、底部宋体中文字幕和库内合成 WAV。按[场景选择矩阵](./references/tutorial-playbook.md)选字幕高亮色，材质或力度有解释作用时替换为具身拟音。 |
| 6 | **视觉与分页** | 默认黑金博物与四角固定展签。按[场景选择矩阵](./references/tutorial-playbook.md)定皮肤、角标和转场，按[故事与表达](./references/anti-ppt-motion-guide.md)选故事引擎。 |
| 7 | **试片与验收** | 默认开头先做 10 秒试片，按[四轨验收规范](./references/model-routing.md)通过后交用户拍板，再分幕推进。 |

指定新配乐或参考图但未提供本地文件时，先索要对应素材。

## 标准制作流水线

1. **查证与拆题**先读一手材料并写 `episodes/<ep-slug>/notes/sources.md`。将所选引擎、3 零件世界、核心洞见、T3 概念与失效边界，以及已确认的皮肤、角标、声音方案写入 `notes/treatment.md`。四栏故事板按[故事与表达](./references/anti-ppt-motion-guide.md)组织，逐幕过删字测试。
2. **测拍与锁帧**复用 `.beats.json` 或跑 [analyze_beats.py](./scripts/analyze_beats.py) 测新曲。按[场景选择矩阵](./references/tutorial-playbook.md)处理配乐段落，按[制作质量红线](./references/craft-guide.md)校准音频。输出 `storyboard.md` 给人看，`timeline.ts` 统一锁定拍点、动作、字幕、机制证据帧与图表起帧。分镜交用户确认，Carbon 审稿通过后进入场景编码。
3. **做分幕与拟音**按拍点写独立场景，复用库内 WAV 或用具身拟音替换。需要新的合成音色时用 [synth_sfx.py](./scripts/synth_sfx.py)。动作音时序及混音按[制作质量红线](./references/craft-guide.md)执行。
4. **先试片，再做全片**先渲染 `pilot-10s.mp4`，用 [make_contact_sheet.py](./scripts/make_contact_sheet.py) 产接触表，过[四轨验收](./references/model-routing.md)后交用户拍板。通过后再做余下各幕。全片再过四轨验收。终片 `final.mp4`、片尾短文献与 `publish.md` 按[制作质量红线](./references/craft-guide.md)验收，归档在 `episodes/<ep-slug>/`。
