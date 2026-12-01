# 视频制作多模型协作与对抗验收规范 · VIDEO-ROUTING v2.2

## 一、协作边界

继承 `ROUTING-RULES v6.4` 的型号白名单、最多 2 层、单批并行 ≤4 叶子、独立复核和额度门槛。主力生产使用 Codex 与 Google 5h 双充裕池；3p 池（`Opus-5.5` / `Sonnet-5.5`）**严禁写代码或跑工具**，仅用于下述两处**极低消耗的零工具单轮审美关卡**（严格遵守 `v6.4 R4` 水位门槛：A 档 ≥15%、B 档 ≥20%、硬底仓 10%，水位不足或不可读时自动回退双充裕池零阻塞）。量化可由执行席实跑，成片由当轮非作者独立验收。

## 二、席位分工

| 池子 | 席位与徽章 | 精确 Model ID 与 Options | 职责 |
|---|---|---|---|
| Codex | 视觉主笔与动效导演 `[6.2-Astra·max]` | `codex / gpt-6.2-astra` · `reasoningEffort:"max", serviceTier:"default"` | `treatment.md` 四栏故事板、当期皮肤的五层视觉、核心分幕代码与定点精修 |
| Codex | 音频工程与量化门禁 `[6.2-Sol·max]` | `codex / gpt-6.2-sol` · `reasoningEffort:"max", serviceTier:"default"` | 测拍、拟音、动态避让、接触表、渲染和 OOM 排查（Track 1） |
| Google 5h | 多模态总控与动态音画 `[4-Neon·xhigh]` | `antigravity / gemini-4-neon` · `thought_level:"xhigh"` | 看参考片、听音、核实 `sources.md`、统筹开拍确认。作为当轮非作者亲看成片并听原声（Track 3） |
| Google 5h | 静态视觉与事实 `[4-Hydrogen·xhigh]` | `antigravity / gemini-4-hydrogen` · `thought_level:"xhigh"` | 只读接触表和关键静帧，查构图、图表、字幕、来源（Track 2） |
| Google 5h | 叙事红队 `[4-Carbon·high]` | `antigravity / gemini-4-carbon` · `thought_level:"high"` | 只读审稿与终片逻辑复审（Track 4），亦为 Neon 冷备 |
| Google 5h | 机械批量衍生 `[Orch-Neon·xhigh]` | `antigravity / gemini-pro-orchestrator-neon` · `thought_level:"xhigh"` | 仅按 v6.4 R2 ④ 处理同构批量与 Codex 限流兜底 |
| 3p | 审美导演终审 `[Opus-5.5·high]` | `antigravity / claude-opus-5-5` · `thought_level:"high"` | 试片/终片技术达标后的**零工具 1 轮电影感审美把关**，或同幕返工僵局破局（守 R4 A 档，禁写码） |
| 3p | 金句与调性定调 `[Sonnet-5.5·high]` | `antigravity / claude-sonnet-5-5` · `thought_level:"high"` | 写码前对已过红队的 1 页剧本做**零工具 1 轮短字幕去 AI 味 + 3 条氛围点睛**（守 R4 B 档；不可用时由 Neon+Carbon 兜底） |

## 三、唯一默认执行拓扑（拓扑 A · Neon 常驻总控）

所有日常视频制作统一走 **拓扑 A**（正式停用由视觉编码席当顶层总控的旧拓扑 B，防止工程师视角过度卷细节导致故事跑偏）：

1. **立项与双审锁稿**：Neon 负责看参考片、查 `sources.md`、与用户完成开拍确认并起草四栏故事板 → Carbon 只读过硬逻辑/拍点/合规红队 → 水位达标时零工具 1 轮派 Sonnet 过**金句与调性审美关**，剧本彻底锁死。
2. **双线并行生产**：Astra 专注按锁定剧本编写分幕视觉（长片可拆多幕由 2–3 个 Astra 并行写互不重叠文件），Sol 同步负责 48kHz 零偏移母带混音、渲染封装与 Track 1 量化断言。
3. **三轨零自审验收 + 审美终关**：Sol 产出成片与接触表后，并行跑 Track 2（Hydrogen 静态构图与事实）+ Track 3（Neon 亲看 `.mp4` 亲听原声）+ 按需 Track 4（Carbon 逻辑复审）；硬伤清零后，水位达标时零工具 1 轮派 Opus 过**电影感审美终关**。汇总精确到帧号的反例交全新 Astra 定点精修。

## 四、六步硬判据分流

| 任务 | 主笔 | 复核 |
|---|---|---|
| ① 参考片、`sources.md` 与开拍确认 | Neon | 用户拍板分镜，Carbon 审稿 |
| ② 创意、视觉与分幕代码 | Astra | 按下节四轨验收 |
| ③ 测拍、拟音、音频校准、渲染与量化 | Sol | 断言与测量产物，Neon 听音抽验 |
| ④ 10 秒试片与终片验收 | 见下节 | 帧号、秒数或逐项实证 |
| ⑤ v6.4 R2 ④ 的同构批量或 Codex 限流 | Orch-Neon | 机械验收加 Hydrogen 抽扫 |
| ⑥ 重磅创意拍板、同幕返工僵局或对外终稿润色 | R4 达标时单轮调用 Opus 或 Sonnet，常规由 Astra、Neon、Carbon 协作 | 有工具席位实跑验证 |

## 五、四轨对抗验收

10 秒试片和终片均过 Track 1–3。Carbon 的开拍前审稿必做，终片在 Neon 参与前序策划、复杂推理或对外重磅发布等需要独立逻辑复核时加挂 Track 4。结论交帧号、秒数、幕编号或逐项实证，硬伤打回。制片数值统一按 [craft-guide.md](./craft-guide.md)。

1. **门禁 1（Track 1）**默认由 Sol 执行，按所选拓扑跑 TypeScript、静态扫描、`ffprobe`、波形偏移与 `ebur128`。断言 `timeline.ts` 合并高亮后的字幕可见字符数符合上限，逐个断言 T3 首次命名帧晚于证据帧。将图表 `F+5` 及首帧、主事件、转场中帧、字幕最密帧纳入 `contact-sheet.png`，试片查短时响度突跳，终片查 LRA 和分段短时响度。
2. **门禁 2（Track 2）**由 Hydrogen 按 [场景选择矩阵](./tutorial-playbook.md) 核对当期皮肤、角标屏幕坐标和字体。扫主体占比、转场重影和黑屏、字幕安全区与实测水印区零碰撞。查删字测试、图表第一眼差异线索、零独立图例和灰度可辨。画面数字、人名、年份、书名与终片短文献逐项回查 `notes/sources.md`，查错别字。
3. **门禁 3（Track 3）**默认由独立席 Neon 亲看 `.mp4` 并听原声，验实际卡点、实击与气声时序、Drop 抽真空和不重复的爆发、叠音与密鼓下的清晰度。看三频运动和视线焦点连贯，核对画面是否死静、字幕是否抢切。
4. **门禁 4**的视觉部分按 [场景选择矩阵](./tutorial-playbook.md) 实看选定的皮肤、角标和转场。Carbon 在 **Track 4** 开拍前审稿、按需复审终片，逐条按 [anti-ppt-motion-guide.md](./anti-ppt-motion-guide.md) 核查引擎 I–IV 的选择、5 把一票否决刀、T1/T2/T3 分流、拨回测试与删字测试，再查钩子、事实口径和发布版权。
5. **门禁 5**规定同一幕最多返工 2 轮，第 3 轮停手重审结构。符合 v6.4 R4 A 档时可在僵局用零工具导演终审。
