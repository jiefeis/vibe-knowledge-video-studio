# 视频制作项目 · 默认制片规约（VIDEO-ROUTING v2.3 / Skill v2.8）

本规约在本项目每个新会话生效。制作新片时加载 [vibe-knowledge-video](skills/vibe-knowledge-video/SKILL.md)，写 Remotion 代码时同时使用 [remotion-best-practices](https://github.com/remotion-dev/skills/tree/a3f4098a2afd0e13f6a6f8c8760e275f75457ea9/skills/remotion-best-practices)。

## 开拍必读

1. [参考视频实操宝典](skills/vibe-knowledge-video/references/tutorial-playbook.md)定义三标杆、唯一场景选择矩阵与转场、拟音手法。
2. [故事拆解与表达](skills/vibe-knowledge-video/references/anti-ppt-motion-guide.md)定义四种故事引擎、3 零件世界、术语与图表分流、四栏故事板及 `CameraRig`。
3. [制作质量红线](skills/vibe-knowledge-video/references/craft-guide.md)定义制片规格、字幕与水印、量化音画与文献门槛。
4. [五轨协作与验收](skills/vibe-knowledge-video/references/model-routing.md)定义席位、拓扑与验收门禁。
5. [配乐目录](assets/bgm/CATALOG.md)记录可用曲目、实测拍点和许可。

## 开拍确认

先核对 **① 选题、受众模式（科普深讲 vs 泛受众宣传片）与核心问题**、**② 一手素材完备性清零（含合并转发/附件/内嵌图与事实分档）或先查证授权**。缺哪项就问哪项。选题三问见制作质量红线，查证和分镜进入 `notes/sources.md` 与 `notes/treatment.md`。用户点名新配乐或参考图时，先取得缺少的本地素材。

| 项目 | 默认配置 |
|---|---|
| **③ 规格** | Remotion 16:9 横屏，帧率和片长按制作质量红线。 |
| **④ 配乐** | `bgm-02` 单曲实测重拍，按场景选择矩阵确定能量与卡点策略。 |
| **⑤ 字幕和拟音** | 不配音，底部宋体字幕与库内合成 WAV，按场景选择矩阵处理高亮或具身拟音。 |
| **⑥ 视觉与分页** | 默认黑金博物与固定展签。按场景选皮肤和角标，用五种转场中的合适手法。 |
| **⑦ 试片与验收** | 先做开头 10 秒试片，完成规定五轨实证（宣传片必挂 Track 5）并交用户拍板，再分幕推进。 |

告知用户「这 5 项已默认锁好，想改哪项提一句即可」。确认时同时记下当期故事引擎 I–IV、皮肤和角标、配乐策略，写码前完成故事板与开拍红队审稿。

封片按五轨协作与验收手册执行（对外宣传片必挂零上下文目标观众模拟席 Track 5）。音频多乐章拼接先用 `scripts/master_audio.py` 实测并重跑测拍再锁 `timeline.ts`；量化门禁统一跑 `scripts/track1_audit.py`，画面问题定位到帧，成片和 `publish.md` 归档到 `episodes/<ep-slug>/`。
