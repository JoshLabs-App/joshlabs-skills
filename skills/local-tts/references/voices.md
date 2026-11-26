# Kokoro 音色与选法

音色名 = 语言字母 + 性别字母 + 名字：`bm_george` = British / male / George。`lang` 不给时脚本按首字母推断。

| 语言 | 女声 | 男声 |
|---|---|---|
| a 美式英语 | af_heart af_bella af_nicole af_aoede af_kore af_sarah af_alloy af_nova af_sky af_jessica af_river | am_puck am_fenrir am_michael am_echo am_eric am_liam am_onyx am_adam am_santa |
| b 英式英语 | bf_emma bf_isabella bf_alice bf_lily | bm_george bm_fable bm_lewis bm_daniel |
| z 普通话 | zf_xiaoxiao zf_xiaobei zf_xiaoni zf_xiaoyi | zm_yunxi zm_yunjian zm_yunxia zm_yunyang |
| e 西班牙语 | ef_dora | em_alex em_santa |
| f 法语 | ff_siwis | — |
| h 印地语 | hf_alpha hf_beta | hm_omega hm_psi |
| i 意大利语 | if_sara | im_nicola |
| p 葡萄牙语（巴西） | pf_dora | pm_alex pm_santa |
| j 日语（要另装 misaki[ja]） | jf_alpha jf_gongitsune jf_nezumi jf_tebukuro | jm_kumo |

每行大致按 Kokoro 官方评级从好到差排（af_heart / af_bella 是公认最自然的两个；英式和男声整体略逊，但够用）。别信表，**先试听**：

```bash
scripts/tts --audition b --text "Sorry, could you say that again?" --out-dir /tmp/voices-b
open /tmp/voices-b
```

## 分配原则

1. **角色 → 音色一对一，写进内容数据。** 每个角色（或每句）带 `voice` 字段，收集脚本原样传给 `tts`。脚本里只保留"没标就用谁"的兜底，兜底只给路人。
2. **性别跟形象走。** 头像是女性就必须用 `?f_*`。Unlearn English 早期全靠默认男声，177 句女角色台词配错，后来逐句补 `voice` 才修好（commit f508766）。
3. **主角/玩家视角 + 词典发音用同一个音色。** 玩家读自己的选项、点单词听发音，都是"我在说"，声音要一致；也别跟任何 NPC 撞。
4. **主要角色之间音色要能一耳分辨。** 女主 / 老太太 / 医生 / 职员各用不同的女声，路人男性统一一个即可。
5. **口音跟场景走。** 故事发生在英国/加拿大/美国，NPC 就用对应口音；跨口音混用没问题（Unlearn English：NPC 英式、玩家美式）。
6. **中文用 z 系列**，同一句里中英混排效果一般，尽量拆成两句分别合成。

Unlearn English 的实际分配（可直接抄）：

| 用途 | 音色 |
|---|---|
| 路人 NPC（官员/司机/店员…） | bm_george |
| 玩家选项、词典单词 | am_puck |
| 女主 Emma | bf_emma |
| 邻居 Ho 太太 | bf_alice |
| 女医生 | bf_lily |
| 女性职员/官员（市政厅、移民局、前台） | bf_isabella |

## 语速与读法

- `speed` 0.85–0.9 适合学习类 App 的慢速朗读；1.0 是正常语速；单词发音保持 1.0，慢了反而拖。
- 数字、时间、缩写按 G2P 规则读，读怪了就把 `text` 改成读法，`key` 保留原文（manifest 的键不变）："9am" → "nine a.m."，"Dr." → "Doctor"，"St." → "Street"。
- 感叹号、问号会影响语调，保留标点；全大写会被当缩写逐字母拼读。
