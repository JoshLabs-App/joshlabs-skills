---
name: companion-avatar
description: >-
  Create a multi-state animated AI companion avatar (idle / working / waving loops as Animated WebP) plus full PWA / iOS / Android app icons for any app, with identity locked from one AI master image.
  为任意 App 创建与合成多状态动态 AI 同伴头像与全端桌面图标（AI 母本锁死身份 + 图生图关键姿态 +
  Python 2.5D 物理网格无缝循环合成 + Animated WebP 240ms 叠化状态机）。当用户提到“做个动态头像”“AI 同事形象”“做待机/工作动画”“生成吉祥物多套风格提案”或为新项目定制同伴角色时使用。
---

# Companion Avatar — 多状态动态 AI 同伴头像与桌面图标通用技能

将任意概念、品牌气质或材质偏好转化为 **100% 身份统一、首尾零跳帧、五端零音频冲突** 的动态 AI 同伴（含 `idle` 待机呼吸歪头眨眼、`working` 戴耳机敲电脑 + 双行状态胶囊、`waving` 唤醒问候/完成庆祝三态无缝动态 `WebP`，以及 Web PWA / iOS / Android Adaptive 全套桌面图标）。

## 为什么不用 `<video>` 或直接 AI 生视频？

1. **零五官漂移与零跳帧**：AI 视频生成常出现毛发闪烁、五官变形、背景灰底不纯及首尾帧断层；本技能用「AI 锁死高清母本 + `NumPy` `2π` 周期双线性网格骨骼形变」保证 100% 同一角色且首尾绝对闭合。
2. **五端零冲突（尤其兼容语音识别 STT 与省电模式）**：在 iOS `WKWebView` 与 Android `WebView` 中，`<video>` 在低电量模式易弹出播放按钮，且开启麦克风语音识别（STT）时会被 `AVAudioSession` 打断暂停；Animated WebP（`image/webp`）走系统原生图片合成器，`0ms` 离线首帧直出、低功耗、与语音输入完全解耦。

---

## 标准四步工作流

### 第 1 步：确定材质风格与角色提案（多方案对比时先出母本提案）
阅读 [材质与角色预设提示词库](./references/style-presets-and-prompts.md) 与机器可读目录索引 [presets/manifest.json](./presets/manifest.json)，可直接复用 `./presets/` 下已精选编译好的 **6 套官方开箱即用成品包（`I / J / G / D / B / A`，均含三态 `20fps` 动态 `WebP`、全端桌面图标及 `1024×1024` 原始高清母本 `*-source-idle-1024.jpg`）**，或按 13 种防恐怖谷高级材质生成新角色提案：
- **`I` · 磨砂羊脂白玉紫光灵珠**（`I-frosted-jade-spirit`）：温润哑光羊脂白玉外壳内透梦幻紫水晶/薰衣草微光（严禁混入黄光），极简克制。
- **`J` · 焦糖麦芽微卷毛泰迪小熊**（`J-curly-teddy-cub`）：手工微卷毛绒质感，纯白底与桌面高对比暖色经典款。
- **`G` · 奶油橘白招财折耳小猫**（`G-silky-plush-kitten`）：极软兔绒贴布工艺，招财灵动小掌柜。
- **`D` · 北欧白瓷配浅枫木小机器人**（`D-nordic-porcelain-bot`）：哑光白瓷外壳 + 天然浅枫木耳盖 + 微表情深色面罩。
- **`B` · 潮玩哑光丝滑软胶小柴犬**（`B-matte-vinyl-shiba`）：潮玩哑光肤感软胶，忠诚元气。
- **`A` · 手作粗纺针毡羊毛小猫头鹰**（`A-needle-felt-owl`）：手工戳戳乐羊毛纤维质感，博学沉稳。

> **硬约束**：所有母本提示词必须要求 **纯平 `#FFFFFF` 背景、胸口以上居中构图、头顶与两侧留足安全白边**，以便完美内切进 `82dp` 圆形头像窗且旋转微倾不裁边。

### 第 2 步：以正面母本做强参考图生图（Image-to-Image Grounding）
1. 先生成 `idle` 正面半身母本，目视检查确认背景纯白、比例圆润、无文字水印。
2. 将该正面母本原图作为参考输入，派生两个同身份姿态：
   - **`working`（回复/思考/算账态）**：3/4 侧面朝右，戴同色系软垫头戴式耳机，双爪/双手搭在无标迷你银色笔记本电脑键盘上，四周留足纯白边距以便整机+角色完整纳入内切圆。
   - **`waving`（可选，唤醒问候/完成庆祝态）**：正面同比例，眼睛变为弯弯笑弧 `◠ ◠`，单侧爪子/小手抬至脸旁挥手（若未单独生成，打包脚本也可直接基于 `idle` 自动合成闭眼微笑弹跳循环）。

### 第 3 步：运行通用合成器一键产出动态 WebP 与全端图标
调用内置脚本 [build_companion_pack.py](./scripts/build_companion_pack.py)（依赖本机 `python3`、`Pillow`、`numpy`、`cwebp`、`img2webp`）：

```bash
python3 scripts/build_companion_pack.py \
  --idle /path/to/idle_base.jpg \
  --working /path/to/working_base.jpg \
  --waving /path/to/waving_base.jpg \
  --out /path/to/output_dir \
  --prefix bibi \
  --app-icons
```

脚本自动完成：
1. 四角近白底色提纯归一至 `#FFFFFF` 并补齐圆形安全内边距；
2. 自动识别浅色脸深色豆豆眼 **或** 深色面罩发光像素眼，合成无重影的自然眨眼帧；
3. 生成三段 `280×280 @ 20fps` 无缝循环动态图：`<prefix>-idle.webp`（呼吸 + 左右好奇歪头 + 眨眼）、`<prefix>-working.webp`（双爪反相交替敲键盘 + 专注微点头 + 屏幕微光反射 + 眨眼）、`<prefix>-waving.webp`（挥手摆动 + 轻快弹跳）；
4. 若传 `--app-icons`，同步输出 `icon-1024.png`（iOS RGB 无透明通道）、`icon-512.png`、`icon-192.png`（PWA）及 `ic_launcher_fg.png`（Android Adaptive `108dp` 安全区前景图）；
5. 输出 `<prefix>-qa-sheet.png` 供代理逐帧目视验收（**必须用 `read_file` 打开目视检查确认眨眼与边缘零伪影**）。

### 第 4 步：接入前端 240ms 三态叠化圆窗与双行状态胶囊
参照 [前端三态叠化与双行胶囊模板](./examples/web-three-state-avatar.md) 接入宿主工程：
- 所有颜色统一引用宿主 `tokens.css`（遵守全局风格硬代码门禁，零野生 `#hex`）；
- 所有状态切换定时器在 JS 中调用 `timer?.unref?.()`，避免阻塞 Node 无浏览器集成测试退出。

> 仓库里的预设只附动态 WebP、头像 PNG 和 QA 检查图；全套 App 图标与 1024 源图为控制体积未附带，需要时用 `--app-icons` 一键重新生成。
> Presets ship only the animated WebPs, avatar PNGs and QA sheets. Run the builder with `--app-icons` to regenerate the full icon set.
