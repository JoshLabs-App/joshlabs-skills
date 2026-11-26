# JoshLabs Skills

[English](README.md) · **简体中文**

一组可直接用在 Claude Code、Codex 以及任何读取 `SKILL.md` 的 AI 代理里的 **Agent Skills（技能）**。由 **JoshLabs 团队**出品，来自我们开发 Web、iOS、Android 多款真实 App 的日常工作，每个都在正式项目里跑过。

<table>
<tr>
<td><img src="skills/companion-avatar/presets/A-needle-felt-owl/A-needle-felt-owl-idle.webp" width="140"></td>
<td><img src="skills/companion-avatar/presets/B-matte-vinyl-shiba/B-matte-vinyl-shiba-idle.webp" width="140"></td>
<td><img src="skills/companion-avatar/presets/D-nordic-porcelain-bot/D-nordic-porcelain-bot-idle.webp" width="140"></td>
<td><img src="skills/companion-avatar/presets/G-silky-plush-kitten/G-silky-plush-kitten-idle.webp" width="140"></td>
<td><img src="skills/companion-avatar/presets/I-frosted-jade-spirit/I-frosted-jade-spirit-idle.webp" width="140"></td>
<td><img src="skills/companion-avatar/presets/J-curly-teddy-cub/J-curly-teddy-cub-idle.webp" width="140"></td>
</tr>
</table>

<sub>上面六个会动的小伙伴都是用 <code>companion-avatar</code> 做的：每个角色先生成一张 AI 母图，再交给确定性的 Python 流水线合成，全程没有用视频模型。</sub>

## 技能列表

| 技能 | 做什么 | 依赖 |
|---|---|---|
| [**companion-avatar**](skills/companion-avatar) | 把一张 AI 角色图做成 **待机 / 工作 / 挥手** 三种状态的循环动态 WebP 同伴头像，同时输出 **PWA / iOS / Android 全套桌面图标**。三种状态下角色长相保持一致，循环首尾不跳帧。自带 6 套成品预设。 | Python 3、Pillow、numpy、`cwebp` / `img2webp` |
| [**local-tts**](skills/local-tts) | **在 Apple Silicon 本机离线批量配音。** 要音质时用 Qwen3-TTS（每批 16 条并行，M 系列芯片上每 1 秒音频约需 0.32 秒），要速度时用 Kokoro-82M。输出体积很小的 `.m4a` 文件和「文本→文件」对照表，附选音色规则以及 Expo 和网页端的播放要点。实测 9.5 小时游戏台词约 3 小时跑完。 | Apple Silicon Mac、`mlx-audio`、ffmpeg |
| [**focused-input-ux**](skills/focused-input-ux) | **一步步录入类界面**（表单、向导、引导流程、现场量数）的十条设计理念和 9 条自检清单，从一款单手拿卷尺使用的现场量尺寸 App 里总结出来。 | 无，纯设计指南 |

## 安装

**Claude Code（插件市场）**

```
/plugin marketplace add JoshLabs-App/joshlabs-skills
/plugin install joshlabs-skills@joshlabs-skills
```

**任何代理：直接复制文件夹**

```bash
git clone https://github.com/JoshLabs-App/joshlabs-skills
cp -r joshlabs-skills/skills/* ~/.claude/skills/     # Claude Code
cp -r joshlabs-skills/skills/* ~/.codex/skills/      # Codex
```

装好后直接用大白话提要求，比如「给我的 App 做个会动的吉祥物头像」「把这些台词全部离线配音」「这个注册向导太难用了，改一下」，代理会自己挑对应的技能。

## 有什么不一样

- **真实项目里用过。** 每条规则背后都有一个真实的 bug 或用户抱怨。例如配音性别必须和角色形象一致，因为曾经有 177 句台词配错了声音。
- **关键环节结果固定。** AI 只负责有创意的那一步，可重复的部分交给脚本，所以每次跑出来的结果都一样。
- **在本机运行。** 配音和头像流水线都在你自己的电脑上跑，不需要 API Key，也没有按次计费。

## 参与贡献

欢迎提 Issue 和 PR，特别欢迎：新的头像预设、更多配音音色或引擎、UX 规则的真实案例。
觉得有用的话，点个 ⭐ 能让更多人看到。

## 许可证

[MIT](LICENSE) © JoshLabs
