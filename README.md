# 视频制作项目

这里存放知识短片的制作方法、Skill、通用脚本和 Remotion 工作台骨架。仓库仅收录可复用资料和测试素材，个人与业务成片留在本地。选曲时先看[配乐目录](assets/bgm/CATALOG.md)，再用同名的 `.beats.json` 把分镜对到 30fps 的节拍帧。

## 目录

| 路径 | 内容 |
| --- | --- |
| `studio/` | Remotion 工作台，测试片输出到 `studio/out/` |
| `assets/bgm/` | 八首曲目的实测节拍、来源和许可说明 |
| `assets/sfx/` | 11 个合成 WAV 拟音，含卡林巴、钟琴、盖章、敲木、翻页和轻转场 |
| `episodes/<每集名称>/` | 本地剧集工作区，仓库仅保留空目录占位 |
| `docs/` | 交互式开拍手册与协作架构图解 |

工作台里的 SmokeTest 可以直接使用仓库自带的合成拟音。制作自己的视频时，可把拟音和已获授权的配乐分别复制到 `studio/public/audio/sfx/` 和 `studio/public/audio/bgm/`，再用 `staticFile()` 读取。

## 两个技能与全编制协作

- [vibe-knowledge-video](skills/vibe-knowledge-video/)（v2.8）沿用第一条教程的四步法，涵盖科普与泛受众宣传双模式、拆题与一手素材清零、拐点数据可视化、多乐章音频拼接校准、逐拍拟音和试片。现行五轨验收按 [VIDEO-ROUTING v2.3](skills/vibe-knowledge-video/references/model-routing.md) 执行。
- `remotion-best-practices` 提供 Remotion 官方的组件、素材、字幕和渲染指南。可从[Remotion 官方技能仓库](https://github.com/remotion-dev/skills/tree/a3f4098a2afd0e13f6a6f8c8760e275f75457ea9/skills/remotion-best-practices)单独安装。

## 配乐速查

先按[配乐目录](assets/bgm/CATALOG.md)查阅来源和授权，再自行准备有权使用的录音。

| 选项 | 文件 | 适用剪法 |
| --- | --- | --- |
| 默认首选（纯享无杂音） | `bgm-02-vibe-knowledge.m4a` | 《We Never / 若如初见》160 秒零杂音纯享版（112.9 BPM，约 0:17 与 1:33 两段起伏） |
| 备选 1（样片直提） | `bgm-01-we-never.mp3` | 《We Never / 若如初见》129 秒样片音轨版（同曲同速，含极轻微原片拟音，适合对照原片） |
| 备选 2（三段 Drop） | `bgm-03-claude-algo-beat.mp3` | Claude 算法小曲 150 秒（115.1 BPM，16.54 / 66.58 / 116.64 秒三次节奏爆发，适合三幕强反转） |

## 常用命令

从仓库根目录进入 `studio/`，按锁定版本安装依赖，再启动工作台。Windows PowerShell 如限制运行脚本，可改用 `npm.cmd` 和 `npx.cmd`。

```sh
cd studio
npm ci
npx tsc --noEmit
npx remotion studio
```

如需导出测试片，在 `studio/` 运行 `npx remotion render SmokeTest out/smoke-test.mp4`。

测拍和接触表脚本需要 FFmpeg 工具，接触表脚本还需要 Pillow。

新增配乐时，在项目根目录运行测拍脚本，把下例中的 `new-track` 换成实际文件名。

```sh
python skills/vibe-knowledge-video/scripts/analyze_beats.py assets/bgm/new-track.mp3 --fps 30 --out assets/bgm/new-track.beats.json
```

10 秒试片或终版出片后，在项目根目录运行自动化 Track 1 质检与视觉接触表脚本。

```sh
python skills/vibe-knowledge-video/scripts/master_audio.py --audit-points assets/bgm/bgm-04-beauty-flow.mp3 --times 10,231.135,426.411
python skills/vibe-knowledge-video/scripts/track1_audit.py --studio studio --episode-src studio/src/episodes/example --video episodes/example/final.mp4 --expected-frames 1800
python skills/vibe-knowledge-video/scripts/make_contact_sheet.py episodes/example/pilot-10s.mp4 --auto 8 --cols 4 --guides --out episodes/example/stills/contact-sheet.png
```
