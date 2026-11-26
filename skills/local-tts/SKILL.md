---
name: local-tts
description: Batch text-to-speech fully offline on Apple Silicon (mlx-audio Qwen3-TTS for quality, Kokoro-82M for speed) — outputs small .m4a files plus a text→file manifest, with voice-casting rules and Expo / web playback notes. 把 App 里的文字批量转成配音/发音音频（TTS）：本机免费跑 Qwen3-TTS（要音质，批 16 并行）或 Kokoro-82M（要快）（mlx-audio，Apple Silicon），输出 64kbps AAC .m4a 并生成"文本→文件"manifest，附音色分配规则、体积估算、Expo/网页端播放与托管要点。凡是要给台词、单词、句子、提示语配音，生成 voice / audio / speech / 发音文件，选音色，做"点一下读出来"按钮，都用这个技能——哪怕用户只说"转音频""加个读音""配个声音"。不用于背景音乐、UI 音效合成、语音识别（STT）。
---

# Local TTS（文字转配音）

> **提示**：只要云端配音就够用（不要离线、不要克隆、不要多角色），edge-tts（如 `zh-CN-YunyangNeural`、`en-US-EmmaMultilingualNeural`）更省事。本技能（本机 Qwen3 / Kokoro）适合要离线、要克隆声音、要多角色多音色的场景。

## 结论先行

- **引擎两档，都走 mlx-audio 在本机 Apple Silicon 跑，免费离线：**
  - **要音质就用 Qwen3-TTS-12Hz-1.7B-CustomVoice**（`mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-bf16`，权重 4.2GB）。语气自然、有情感起伏。单条串行慢（每 1 秒音频要 1.7 秒），**必须用 `model.batch_generate()` 按批 16 条并行**，M5 Pro 上每 1 秒音频只要 0.32 秒。实测：1.1 万句台词 + 4 千单词（9.5 小时音频）约 3 小时跑完。 同机严格对比（预热后同样 16 条）：逐条 3.1 秒/条，批 8 快 1.9 倍，批 16 快 2.6 倍；两个 Qwen3 任务同时跑会抢 GPU，各慢一半，排队跑。现成批量脚本：`scripts/tts_qwen3.py`（JSONL 进、m4a 出、断点续跑、可疑时长记录）。英语可用音色只有 4 个：ryan / aiden 男，vivian / serena 女；角色更多时用 `instruct` 风格指令拉开区别，还不够就用 **Base 模型克隆**：先用 VoxCPM2 按一段文字描述造一个 3–10 秒的参考音（例如为 officer、clerk、banker、doctor 各写一段音色描述），再 `generate(text, ref_audio, ref_text)` 出声；克隆一批只能共用一个参考音，按参考音分组提交，且不能带 instruct。中文也能用 Qwen3（`lang_code="chinese"`，vivian / serena / uncle_fu 都行，已试听），不必再回 Kokoro。参数名是 `lang_code="english"`，不是 language。
  - **要快、量大不挑音质就用 Kokoro-82M**（`prince-canuma/Kokoro-82M`，300MB）。模型常驻时一句约 0.3 秒，音色多（54 个）但比较平。
- **输出：24kHz 单声道 → macOS 自带 afconvert 压成 64kbps AAC .m4a。** 约 8KB/秒，一句短台词 15–40KB。iOS/Android/浏览器都能直接播，不需要 ffmpeg。
- **不用云 TTS**（ElevenLabs / OpenAI / Azure）：上万句要花钱、要联网、要管 key，跟离线优先原则冲突。只有明确要"更有情感、克隆某个人的声音"时再另议。
- **不用 Chatterbox**：音色更有起伏，但本机单句要跑几分钟，已试过放弃（mlx-audio 装着，模型 ResembleAI/chatterbox，想试随时能加）。
- **不用系统 `say`**：音质差、音色不可控。

## 用法

**1. 环境（每台机器一次）**

```bash
bash scripts/setup.sh
```

建共享的 `~/.venv-tts`，装 mlx-audio + misaki[en,zh]，预下载 Kokoro 权重（约 300MB，到 ~/.cache/huggingface）。`scripts/tts` 找环境的顺序：`$TTS_PYTHON` → `~/.venv-tts` → 从当前目录向上找 `scripts/.venv-tts`（Unlearn English 项目里已有一个，可直接用）。

**2. 单句试听 / 挑音色**

```bash
scripts/tts --text "Hello there." --voice bm_george --out /tmp/hello.m4a
scripts/tts --audition b --text "Nice to meet you." --out-dir /tmp/voices   # 把英式全部音色各念一遍
scripts/tts --list-voices
```

**2b. Qwen3 批量（通用脚本，任何 App 直接用）**

```bash
scripts/tts-qwen3 --jobs lines.jsonl --out-dir content/audio --batch 16 [--format mp3 --bitrate 32000]
```

JSONL 每行：`{"text": "...", "voice": "serena", "instruct": "Warm, reverent, unhurried scripture reading.", "lang": "english", "tempo": 0.94, "out": "JHN-3-16-32kbps.mp3"}`；克隆写 `{"text": "...", "ref": "voices/clerk.wav", "ref_text": "参考音原文"}`。
已存在的输出跳过、按（文本|音色|指令|语速）缓存、超长自动重试、原子写文件；`--format mp3` 走 ffmpeg，`m4a` 走 afconvert。脚本 `scripts/tts_qwen3.py` 顶部有完整说明。

**3. 批量（Kokoro 老流程）**

项目里写一个收集脚本（Node 或 Python 都行），从内容源把"所有要配音的文本 + 该用哪个音色"收成 JSONL，再交给 `tts`：

```jsonl
{"text": "Hello! Passport, please.", "voice": "bm_george"}
{"text": "I'm here to meet someone.", "voice": "am_puck"}
{"text": "你好，请出示护照。", "voice": "zf_xiaoxiao"}
```

```bash
scripts/tts --jobs lines.jsonl --out-dir content/audio --manifest content/audio-manifest.json --manifest-base .
```

- 模型只加载一次；输出文件已存在就跳过，所以可以反复跑、只补新增的（`--force` 全部重做）。
- 文件名 = `slug(text 前 40 字) + "-" + md5(text)[:8] + ".m4a"`，跟 Unlearn English 现有 1.5 万个文件同一套规则；文本改了就是新文件，旧文件不会自动删。
- manifest 是 `{text: 相对路径}` 的 JSON，合并进已有文件；`--manifest-base` 决定路径相对谁（网页版一般相对站点根目录）。
- `--dry-run` 先看会生成哪些文件、多少条，再真跑。
- 收集台词的逻辑按项目自己写：从内容文件里抽出 `{text, voice}` 生成 JSONL 再交给本技能（不要一句起一个进程，会慢约 20 倍）。

## 多人对话、长文本、经文（榴莲英语与 AskBible 的做法）

- **多人对话必须一句一条各带音色再拼。** Qwen3 与 Kokoro 一次调用都只有一个音色，也都不输出句子时间点：整段一次生成切不回句子。榴莲英语的做法：导出脚本按引号和「谁 says」把每句拆成「旁白 / 说话人」片段，各自合成，段间静音 120 ms，句间 250 ms，段落间 600 ms，拼成每句一个文件 + 整课一个文件；App 用每句时长按同一套间隔规则反推整课时间轴（AAC 固定偏移 110–135 ms，不累积）。脚本：`01榴莲英语/content/tools/export_lesson.py`、`tts.py`、`tts_batch.py`。
- **说话人固定音色、路人按身份取池、同一课内一致**；未登记的说话人脚本直接报错，不静默配错音。
- **超长保护**：Qwen3 偶尔多念字或跑飞。规则：音频秒数 > 0.9 + 0.55×词数 视为异常，重试最多 4 次（后两次去掉 instruct），取最短。
- **变速**：Qwen3 的 `speed` 参数还不生效，用 ffmpeg `atempo`（A1 0.9、A2 0.95）。
- **经文 / 长段落**：按节（verse）一条一件，不要整章一条：一条超过约 5 分钟（4096 codec token）会截断，且整章一次生成没法做逐节高亮。整章音频 = 逐节文件拼接，间隔 300–400 ms，同时天然得到逐节时间点。
- **AskBible 现状**：金句英中各 4242 条，OpenAI gpt-4o-mini-tts（voice cedar，speed 0.94，指令「沉稳、成熟男声、略慢」，念「经文 + 出处」），ffmpeg 转 32kbps mp3，文件名 `{BOOK}-{章}-{节}-32kbps.mp3`，放 R2 直链点播。换 Qwen3 的对应写法：中文 `voice: uncle_fu` 或 `serena`，英文 `ryan` 或 `serena`，`instruct: "Calm, deep, mature voice, slightly slower than normal, steady and reverent."`，`tempo: 0.94`，`--format mp3 --bitrate 32000`，`out` 沿用原文件名即可直接替换上传；8484 条按批 16 约 1.5 小时。整本圣经 1189 章（中文 CUV 已有真人版 cuv-v20，是否替换另议）按节生成约 3.1 万条，约 7 小时。

## 音色分配（具体音色列表和试听方法看 references/voices.md）

- **按角色固定音色**，一个角色从头到尾一个声音；音色写进内容数据（每句/每个角色一个 `voice` 字段），不要靠脚本里的默认值。
- **性别必须跟角色形象一致。** Unlearn English 曾因为默认男声把 177 句女角色台词配成男声（commit f508766），修了半天。
- 玩家/主角视角的句子、词典单词发音 → 一个固定的"中性叙述"音色，全项目一致；路人 NPC 用统一的一男一女即可。
- 英文默认组合：路人 `bm_george`（英式男）、玩家/词典 `am_puck`（美式男）、女主 `bf_emma`、老太太 `bf_alice`、女医生 `bf_lily`、女职员 `bf_isabella`。中文用 `zf_xiaoxiao` / `zm_yunxi`。

## 体积与托管（代码模式看 references/playback.md）

- 估算：64kbps → 每句 15–40KB，1 万句约 250MB。**不要全部打进 App 包。**
- 首章/首屏那几十上百句用 `require()` 打包保证秒开；其余放对象存储，运行时按 manifest 拼 URL、下载到本地缓存再播。
- 托管必须支持 HTTP Range（返回 206）：**Cloudflare R2 可以，Cloudflare Pages 不行**——Pages 只回 200 全量，iOS AVPlayer 在线播放会全部失败，Unlearn English 就是因此从 Pages 迁到 R2 的。
- 网页版直接 `new Audio(src)`，src 从 manifest 查。

## 常见坑

- 每次起 `python -m mlx_audio.tts.generate` 都要重新加载模型（5–7 秒）。上百句以上一定走 `scripts/tts` 批量，不要一句起一个进程。
- 直接用 mlx-audio CLI 时要加 `--join_audio`，否则长句按标点拆成 `xxx_000.wav`、`xxx_001.wav`。
- 中文要 `lang=z` + `zf_*/zm_*` 音色（setup.sh 装了 misaki[zh]）；日文要 misaki[ja]，没装。
- 数字、缩写、专有名词读得怪，就把 text 改成读法（"9am" → "nine a.m."），manifest 的 key 用 `key` 字段保持原文。
- 只在 Apple Silicon macOS 上跑；Linux/Intel 机器没有 mlx，要换 CPU 版 kokoro-onnx 或云服务。
- Qwen3 批量克隆一批只能一个参考音，混了不同 ref 会报错；内置音色一批可混。
- 两个 TTS 进程同时给同一批文件出声会互删临时文件：临时文件名带 pid，输出先写临时名再 `os.replace`。
- **拼接多条音频不要用 ffmpeg concat demuxer 混格式**：清单里混了 PCM 静音 wav 和 AAC m4a，ffmpeg 会拿第一个文件的流参数套到后面全部文件上，结果是开头杂音、后面基本没声——而且产物能正常打开、时长也对，只有体积明显偏小能看出不对（查经对谈 2026-09-19：1.9MB vs 应有的 10.7MB）。正确做法是先把每条 `ffmpeg -f f32le` 解成数组，在内存里拼好静音间隔，最后统一编一次码。顺便逐条按有声部分的 RMS 归一（不同内置音色天生差约 7dB）。
- **Qwen3 约 2% 的概率念完第一句就停**，不报错、时长看着也正常，很容易当成语气停顿蒙混过去。检法：音频秒数 ÷ 0.225 估出「念了多少字」，低于原文字数的 0.72 倍就是截断；命中的那条拆成单句分别合成再拼回去即可。**不要为这 2% 把所有行都拆句合成**，合成时间会翻三倍。现成实现：`01查经/scripts/build_dialogue_audio.py` 的 `fix_truncated()`。
- **回读核对**：抽样把生成的音频用 Whisper 转回文字和原文比，能抓到漏念、多念、跑飞（AskBible 里有现成环境 `scripts/whisper-env`）。一行即可：`.../whisper-env/bin/python -c "import whisper,sys; m=whisper.load_model('base'); print(m.transcribe(sys.argv[1], fp16=False)['text'])" out/xx.mp3`。Whisper base 自己会把 begotten 听成 but gotten、独生子听成毒生死，看大意不看错别字；要严就用 small / medium。
- Qwen3 两个模型（CustomVoice 4.2GB + Base）各加载一次要 10–20 秒，小批量任务的平均耗时会被加载时间拉高，别拿几条的结果估吞吐。
