---
name: vibe-knowledge-video
description: >-
  Use this skill whenever the user asks to create a knowledge explainer video,
  "Vibe 知识大赏" style video, employee/product showcase promo video, Remotion
  animated science/history/concept video, or says "我要做视频 / 帮我做一条视频".
  Enforces a mandatory item-by-item intake confirmation gate (including audience
  mode: explainer vs 60s promo), exhaustive source audit, anti-template treatment,
  multi-movement beat-locked audio mastering, procedural SFX synthesis,
  data-inflection visual craft, and a 10-second pilot-first Remotion workflow
  with 5-track verification (including zero-context target-audience review).
---

# Vibe 知识大赏视频制作技能（v2.8）

在当前项目中制作知识短片或全员宣传短片。开拍前阅读项目 `AGENTS.md`、`assets/bgm/CATALOG.md` 和以下手册。写 Remotion 代码时配合 `remotion-best-practices`。

- [故事与表达](./references/anti-ppt-motion-guide.md)涵盖故事引擎 I–IV、泛受众宣传模式、3 零件世界、反卡片与拐点曲线铁律、实拍轻脱敏、术语分流、9 类图表和四栏故事板。
- [参考与场景选择](./references/tutorial-playbook.md)收录三个标杆和皮肤、角标、字幕色、配乐与拟音的唯一选择矩阵。
- [制作质量红线](./references/craft-guide.md)定义规格、字幕、图表抽验、多乐章音频拼接与母带、Remotion 防坑与片尾文献。
- [VIDEO-ROUTING v2.3](./references/model-routing.md)定义开拍前红队审稿、试片和终片的五轨验收（新增零上下文目标观众模拟席）。

## 铁律 0 · 开拍前逐项确认

每次新片先逐项核对。把缺少的必填内容一次要齐，明确告知用户「这 5 项已默认锁好，想改哪项提一句即可」。确认时记下本期所选的**受众模式（科普深讲 vs 泛受众宣传片）**、故事引擎 I–IV、皮肤和角标方案、配乐策略。

| # | 确认项 | 本期核对 |
|---:|---|---|
| 1 | **选题、受众模式与核心问题** | 必填。先确认受众是「垂类科普观众」还是「非专业泛员工/大众宣传」；用选题三问明确 3 秒钩子、贯穿视觉线索与后段反转/拐点。 |
| 2 | **知识素材与完备性清零** | 必填。核对一手文案、案例、群聊、附件或数据。若源头含 IM/云盘，必须显式清零合并转发、压缩包/PPT 内嵌图与真实人数扣减；缺资料时取得先查证授权。 |
| 3 | **视频规格与比例** | 默认 Remotion 16:9 横屏（科普 90–150s，宣传片按需锁 60s），规格见[制作质量红线](./references/craft-guide.md)。 |
| 4 | **配乐与卡点** | 默认 `bgm-02` 单曲实测重拍。需强戏剧起伏（如压抑铺垫 → AI 拐点 Drop → 留白 → 昂扬收尾）时，按[制作质量红线](./references/craft-guide.md)先实测切点 `ebur128`/RMS 再多乐章拼接并重跑测拍。 |
| 5 | **字幕与拟音** | 默认不配音、底部宋体中文字幕（加半透明深色衬底防看字疲劳）和库内合成 WAV。按[场景选择矩阵](./references/tutorial-playbook.md)选字幕高亮色，材质或力度有解释作用时替换为具身拟音。 |
| 6 | **视觉与分页** | 默认黑金博物与四角固定展签；数据驱动/成果拐点宣传片可选深钴蓝×流光金数据电影风。严禁卡片堆砌与直线平推，按[故事与表达](./references/anti-ppt-motion-guide.md)选异构动态图表与故事引擎。 |
| 7 | **试片与验收** | 默认开头先做 10 秒试片，按[五轨验收规范](./references/model-routing.md)通过后交用户拍板，再分幕推进。对外宣传片必挂「目标观众模拟席（Track 5）」做两轮零上下文盲审。 |

指定新配乐或参考图但未提供本地文件时，先索要对应素材。

## 标准制作流水线

1. **全量查证与拆题**先读一手材料并写 `episodes/<ep-slug>/notes/sources.md`：按「采集清零清单」核对全部文本/合并转发/附件/内嵌图，严格分栏标注 `[现状基线]`、`[实测/已落地]`、`[预估/目标]`、`[课堂示范]` 并单列外部案例防污染红线。将所选受众模式、引擎、3 零件世界、核心洞见、T3 概念与失效边界，以及皮肤、角标、音乐段落方案写入 `notes/treatment.md`。四栏故事板按[故事与表达](./references/anti-ppt-motion-guide.md)组织，逐幕过删字测试；宣传片模式必须彻底重写文案，禁止照搬内部汇报材料。
2. **先定音频，再锁拍点与脚本双审**多乐章拼接前先用 [master_audio.py](./scripts/master_audio.py) `--audit-points` 实测候选切点响度与尾音，拼接生成 48kHz 母带后**必须重跑 [analyze_beats.py](./scripts/analyze_beats.py)** 输出实际节拍，再锁死 `storyboard.md` 与 `timeline.ts`（杜绝先算理论帧再拼音频导致的 3–4 帧漂移）。分镜过 Carbon 叙事红队（+ 宣传片必过 Track 5 目标观众盲审）PASS 后再编码。
3. **做分幕、资产轻脱敏与混音**按实测拍点写独立场景，真实照片与界面严守「同源诚实性」「轻度浅景深脱敏」与 `objectFit: 'contain'` 防裁切规则。复用库内 WAV 或用 [synth_sfx.py](./scripts/synth_sfx.py) 合成音色，用 [master_audio.py](./scripts/master_audio.py) 按 `timeline.ts` 精确混音并自动校准响度与峰值。
4. **先试片，再做全片与五轨验收**先跑 [track1_audit.py](./scripts/track1_audit.py) 过静态/全源码 T3 扫描与字幕断言，渲染 `pilot-10s.mp4` 并用 [make_contact_sheet.py](./scripts/make_contact_sheet.py) 产带辅助线接触表，验收通过后再出全片 `final.mp4`。终片同时过 Track 1（`track1_audit.py`）、Track 2（静态视觉与同源诚实性）、Track 3（亲看 MP4 亲听音乐转场与卡点）、Track 4（叙事红队）及按需 Track 5（零上下文目标观众盲看），连同片尾短文献与 `publish.md` 归档至 `episodes/<ep-slug>/`。
