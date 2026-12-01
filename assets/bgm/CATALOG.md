# 配乐目录

仓库提供节拍索引与来源说明。使用录音前请核对许可并自行准备音频。

时长由 `ffprobe` 读取。BPM 和逐拍位置来自 `analyze_beats.py --fps 30`，小节首拍对应 `downbeats_frame`，强音对应 `accents_frame`。

| 选择 | 文件 | 时长（秒） | BPM | 小节重拍数 | 强音数 | 曲风与剪辑定位 | 来源与音轨许可 |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| 默认首选（纯享无杂音） | `bgm-02-vibe-knowledge.m4a` | 160.090 | 112.914 | 75 | 86 | **《We Never / 若如初见》纯享无杂音版**（约 0:17 与 1:33 两段大节奏起伏，157 秒起自然淡出，无原片骰子/落珠杂音，最适合直接成片卡点） | 来源为 864★ 开源仓 andyhuo520/vibe-knowledge（仓库代码与文档 MIT；音轨原标注用于该工具制作的视频，对外商用发布前建议确认版权）。[来源许可说明](https://github.com/andyhuo520/vibe-knowledge/blob/main/NOTICE.md) |
| 备选 1（样片直提） | `bgm-01-we-never.mp3` | 129.000 | 112.915 | 61 | 70 | 《We Never / 若如初见》样片音轨版（与上一首同曲同速，含极轻微原片骰子/落珠拟音） | 样片音轨的节拍参考，适合对照原片节奏；正式剪辑优先用上方纯享版 `bgm-02-vibe-knowledge.m4a`。 |
| 备选 2（三段 Drop） | `bgm-03-claude-algo-beat.mp3` | 150.082 | 115.117 | 71 | 97 | Claude 算法小曲，三次节奏爆发约在 16.54、66.58、116.64 秒，适合三幕强反转结构 | 来源为 aliangSSS/aliang-knowledge-video（仓库代码与文档 MIT，音轨版权归原作者，对外发布前需确认许可）。[来源许可说明](https://github.com/aliangSSS/aliang-knowledge-video#%E7%89%88%E6%9D%83%E4%B8%8E%E8%AE%B8%E5%8F%AF) · [原曲段落](https://github.com/aliangSSS/aliang-knowledge-video/blob/main/references/bgm.md) |
| AI 产品 / 极简科技 | `bgm-04-beauty-flow.mp3` | 433.398 | 107.980 | 195 | 275 | **Beauty Flow** · 合成器琶音配轻打击，适合 AI 产品演示、工具工作流和方法论分步讲解 | “Beauty Flow” Kevin MacLeod (incompetech.com) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [官方曲目](https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1900008) · [官方 MP3](https://incompetech.com/music/royalty-free/mp3-royaltyfree/Beauty%20Flow.mp3) |
| 悬疑解密 / 商业推理 | `bgm-05-rising-tide.mp3` | 277.420 | 106.001 | 120 | 137 | **Rising Tide** · 合成器与打击乐稳定推进，适合线索串联、侦探翻案和商业因果推演 | “Rising Tide” Kevin MacLeod (incompetech.com) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [官方曲目](https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1900010) · [官方 MP3](https://incompetech.com/music/royalty-free/mp3-royaltyfree/Rising%20Tide.mp3) |
| 高燃反转 / 工程闯关 | `bgm-06-the-complex.mp3` | 267.755 | 103.997 | 111 | 181 | **The Complex** · 机械感打击乐逐步推高张力，约 1:46 进入更强段落，适合系统崩塌、工程难题揭晓 | “The Complex” Kevin MacLeod (incompetech.com) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [官方曲目](https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1300025) · [官方 MP3](https://incompetech.com/music/royalty-free/mp3-royaltyfree/The%20Complex.mp3) |
| 人文思辨 / 心理学 | `bgm-07-perspectives.mp3` | 718.054 | 59.997 | 176 | 283 | **Perspectives** · 有机合成器、钢琴、长笛及轻打击乐，适合心理学概念、人文思辨和温暖的故事复盘 | “Perspectives” Kevin MacLeod (incompetech.com) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [官方曲目](https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1300027) · [官方 MP3](https://incompetech.com/music/royalty-free/mp3-royaltyfree/Perspectives.mp3) |
| 宇宙尺度 / 未来科普 | `bgm-08-equatorial-complex.mp3` | 240.065 | 79.993 | 62 | 83 | **Equatorial Complex** · 空灵合成器与带人声质感的铺底，适合尺度旅行、宇宙全景和未来情景推演 | “Equatorial Complex” Kevin MacLeod (incompetech.com) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [官方曲目](https://incompetech.com/music/royalty-free/index.html?isrc=USUAN2300008) · [官方 MP3](https://incompetech.com/music/royalty-free/mp3-royaltyfree/Equatorial%20Complex.mp3) |

## 节拍文件怎么用

每首配乐旁有一个同名的 `.beats.json`。`beats_frame` 逐拍计数，`downbeats_frame` 适合放场景切换，`accents_frame` 适合寻找强音。帧号均以音频起点和 30fps 为基准。

测量时先对同长度的分析副本做 `highpass=f=1200`，让节拍信号更明显。第二首保留了上游的 `bgm-02-vibe-knowledge.meta.json`。第二、三首的小节首拍用上游时间点校准，第一首通过两段音轨的波形对齐校准。三首播放音频都保留原始版本的时序。

新曲按 30fps 测拍，脚本以每 4 拍为一组推断小节首拍。Beauty Flow 和 The Complex 在官网 BPM ±2 的范围内从原音频重测。Perspectives 对分析音频做 6 kHz 高通后，在 57–61 BPM 范围重测，官网标注 59 BPM，实测约 60 BPM。Equatorial Complex 由脚本自动估计，最后一个逐拍标记在 3:05.049，2:56.496 至 3:05.041 有约 8.5 秒低于 −50 dBFS 的极静段。

使用新曲时，把表中的曲名、作者、来源和许可链接放在视频简介或片尾，并注明实际改动，例如截取、循环或淡入淡出。

## 新曲音轨体检

以下为官方原件的测量值。响度与真实峰值由 `ffmpeg` 的 `ebur128=peak=true` 测得。成片按项目母带门槛复测综合响度 `-14 ± 1.5 LUFS` 和真实峰值 `≤ -1.0 dBTP`。

| 文件 | 编码 | 采样率 | 综合响度（LUFS） | 真实峰值（dBTP） |
| --- | --- | ---: | ---: | ---: |
| `bgm-04-beauty-flow.mp3` | MP3 | 44.1 kHz | -17.8 | -0.4 |
| `bgm-05-rising-tide.mp3` | MP3 | 44.1 kHz | -18.1 | -1.1 |
| `bgm-06-the-complex.mp3` | MP3 | 44.1 kHz | -12.7 | +0.5 |
| `bgm-07-perspectives.mp3` | MP3 | 44.1 kHz | -16.5 | -0.1 |
| `bgm-08-equatorial-complex.mp3` | MP3 | 44.1 kHz | -25.5 | -7.4 |

## 热门 Vibe 知识大赏商用名曲参考单（需自备合规授权）

抖音、B 站选曲时可参考下列风格。平台常见写法可能对应多个版本，商用前核对实际录音版本及授权范围。

| 曲目或平台检索名 | 适用场景 |
| --- | --- |
| 《开智小曲 (Vibe 知识大赏)》 | 科普开场、连续提出问题、认知反转揭晓 |
| 《千年之后 (氛围纯音)》 | 历史跨度、考古遗迹、时间流逝与安静结尾 |
| 《Experience》 | 人物成长、情感回收、由静入强的故事高潮。[Ludovico Einaudi 官方曲目表](https://ludovicoeinaudi.com/in-a-time-lapse/) |
| 《Interstellar》原声 / 《Time》 | 《Interstellar》原声适合宇宙尺度与探索，《Time》出自《Inception》，适合回忆交错与逐层揭晓。[《Interstellar》原声](https://www.watertower-music.com/release/interstellar-original-motion-picture-soundtrack-expanded-edition/) · [《Inception》原声](https://hans-zimmer.com/product/inception/) |

取得授权并导入本地后，在项目根目录执行以下命令，将两个文件名换为同一个曲目名。

```sh
python skills/vibe-knowledge-video/scripts/analyze_beats.py assets/bgm/authorized-track.mp3 --fps 30 --out assets/bgm/authorized-track.beats.json
```
