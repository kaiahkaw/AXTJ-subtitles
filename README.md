# 🚫 洪伟翔 vs 陆兆福 — 言论转变分析项目（已归档）

**原始路径:** `~/projects/hong-loke-analysis/`
**归档位置:** `kaiahkaw/AXTJ-subtitles`

> ⚠️ **本项目已于 2026-06-29 正式停止。** 所有自动转录、监控 cron job 已删除。
> 源代码已迁移至 [`kaiahkaw/AXTJ-subtitles`](https://github.com/kaiahkaw/AXTJ-subtitles) 仓库。

## 项目目的（存档参考）

追踪记录洪伟翔（Ang Woei Shang）对陆兆福（Loke Siew Fook）的言论转变：
- 2023年：平衡批评，给予"70分"评价
- 2025年：全面批评上升至诽谤诉讼（25 June 2026）
- 转折点假说：Ep021 (15/3/2025)「火箭黨選：林神退選？陸說啥？」

## 目录结构

```
hong-loke-analysis/
├── README.md               # 本文件
├── videos/
│   ├── self-produced/      # 洪伟翔自产视频 (18部 .webm)
│   ├── melody/             # 2023 Melody 基线视频
│   └── guanjian-ludian/    # 关键陆点系列 (待下载)
├── transcripts/
│   ├── self-produced/      # Whisper 转录输出
│   ├── melody/             # 2023 Melody 转录 (921 segments)
│   └── guanjian-ludian/    # 关键陆点 YouTube 字幕 (5/7集)
├── analysis/
│   ├── loke_tone_shift_analysis.md   # 2023 vs 2025 对比分析
│   ├── episode_timeline.md           # 升级时间线元数据
│   └── hong_28_videos.txt            # 28部视频完整分类列表
├── drafts/
│   └── posts/
│       ├── part1-timeline-bomb.md        # FB草稿1：时间线
│       ├── part2-minister-vs-citizen.md  # FB草稿2：部长vs公民
│       ├── part3-platform-bites-back.md  # FB草稿3：平台反噬
│       └── part4-systemic-analysis.md    # FB草稿4：系统分析
├── scripts/
│   ├── postprocess_transcript.py   # 后处理管线（纠错+标注+段落提取）
│   ├── watch_transcripts.sh        # Whisper 输出轮询监控
│   ├── transcribe_melody.py        # Melody 转录脚本
│   └── transcribe_melody2.py       # Melody 转录脚本 v2
└── references/             # 参考资料
    └── (electiondata-my-api 技能提供基线数据)
```

## 文件清单

### 视频（18+2部，~2.2GB）

**洪伟翔自产（18部 .webm）：**

| 文件 | 大小 | 说明 |
|------|------|------|
| ep021.webm | 87MB | 94min — 转折点假说焦点 |
| ep027.webm | 138MB | 155min — 诉讼文件相关 |
| ep028.webm | 103MB | 排队待处理 |
| 1DhUC62xSC0.webm | 117MB | — |
| 5rSWxuayy_Q.webm | 142MB | — |
| 8KpN3rFOsDY.webm | 117MB | — |
| 9wy7izc12x4.webm | 127MB | — |
| c4LFr9q-tNw.webm | 105MB | — |
| E3Ci7dhk5Ns.webm | 122MB | — |
| eN9geOsmBlM.webm | 125MB | — |
| ESMUTX0DbLE.webm | 117MB | — |
| fJ_Vn5vMgEY.webm | 105MB | — |
| l8i-9AKfoWM.webm | 128MB | — |
| T-mA6tHJbtI.webm | 98MB | — |
| T6fNL5C8PVk.webm | 120MB | — |
| UcRg6bMVdRs.webm | 128MB | — |
| Vkcz-7FYyB0.webm | 129MB | — |
| YNJLFRYkjdY.webm | 114MB | — |

**Melody 2023（2部）：**
- melody2023.webm (27MB) — 2023年Melody节目原片
- lokeshort.webm (2.6MB) — 相关短片段

### 关键陆点字幕（5/7集，YouTube CC下载）

| 集数 | 长度 | 格式 | 字数 |
|------|------|------|------|
| EP03 — 沙巴州选 | 50min | TXT + JSON | ~14,800 |
| EP04 — 吞八蛋的信心危机 | 64min | TXT + JSON | ~19,500 |
| EP05 — 2026改革议程 | 49min | TXT + JSON | ~13,200 |
| EP06 — 庙宇执法与7月12特大 | 69min | TXT + JSON | ~19,700 |
| EP07 — 森美兰政治危机（陆本人） | 43min | TXT + JSON | ~12,000 |

### 分析文档
- `analysis/loke_tone_shift_analysis.md` — 2023 vs 2025 核心对比
- `analysis/episode_timeline.md` — 完整时间线元数据
- `analysis/hong_28_videos.txt` — 28部相关视频分类列表

## 转录进度

- ✅ Melody 2023 — 完成 (921 segments)
- ⏳ Ep021 (94min) — faster-whisper medium 运行中
- ⏳ Ep027 (155min) — faster-whisper medium 运行中
- ⬜ Ep028 (115min) — 排队
- ⬜ 其余15部 — 排队

## 外部数据源

- ElectionData.MY API（技能: `electiondata-my-api`）
- YouTube 频道：洪伟翔 @AXTNJI，关键词 TheKeywords @TheKeywordsMY
- 诉讼文件：25 June 2026

## 相关 Memory 记录

- 洪伟翔 = Ang Woei Shang，4次陆兆福嘉宾 (377K总曝光)
- Whisper 常误「陆兆福」为「陆赵府」
- YT @AXTNJI
