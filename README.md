# JoshLabs Skills

**English** · [简体中文](README.zh-CN.md)

Battle-tested **Agent Skills** for Claude Code, Codex and any agent that reads `SKILL.md`. Built by the **JoshLabs team** while shipping real apps across Web, iOS and Android, and each one has been used in production.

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

<sub>All six animated companions above were made with <code>companion-avatar</code>: one AI master image per character, then a deterministic Python pipeline. No video model was involved.</sub>

## Skills

| Skill | What it does | Needs |
|---|---|---|
| [**companion-avatar**](skills/companion-avatar) | Turns one AI-generated character into a looping **idle / working / waving** Animated WebP companion and a full **PWA / iOS / Android icon set**. The character's identity stays locked across states, and the loops have no frame jumps. It includes 6 ready-made presets. | Python 3, Pillow, numpy, `cwebp` / `img2webp` |
| [**local-tts**](skills/local-tts) | **Offline batch text-to-speech on Apple Silicon.** Uses Qwen3-TTS when quality matters (batched 16 at a time, about 0.32 s per second of audio on an M-series chip) and Kokoro-82M when speed matters. It outputs small `.m4a` files plus a text→file manifest, and includes voice-casting rules and Expo / web playback notes. It has generated 9.5 hours of game dialogue in about 3 hours. | Apple Silicon Mac, `mlx-audio`, ffmpeg |
| [**focused-input-ux**](skills/focused-input-ux) | Ten principles and a 9-point self-check for **step-by-step input UIs** such as forms, wizards, onboarding and measurement flows. The rules are distilled from an on-site measuring app used one-handed with a tape measure. | Nothing: pure guidance |

## Install

**Claude Code (plugin marketplace)**

```
/plugin marketplace add JoshLabs-App/joshlabs-skills
/plugin install joshlabs-skills@joshlabs-skills
```

**Any agent: copy the folders**

```bash
git clone https://github.com/JoshLabs-App/joshlabs-skills
cp -r joshlabs-skills/skills/* ~/.claude/skills/     # Claude Code
cp -r joshlabs-skills/skills/* ~/.codex/skills/      # Codex
```

Once installed, ask in plain words. For example: *"make an animated mascot avatar for my app"*, *"voice all these dialogue lines offline"* or *"this signup wizard feels clumsy, fix it"*. The agent picks the right skill.

## Why these are different

- **Used in production.** Every rule was paid for by a real bug or a real user complaint. One example: the gender of a voice must match the character's portrait, because 177 lines once shipped with the wrong one.
- **Deterministic where it counts.** AI is used for the creative step. Scripts handle the repeatable part, so the results are identical on every run.
- **Local-first.** The TTS and avatar pipelines run on your own machine, with no API keys and no per-call cost.

## Contributing

Issues and PRs are welcome, especially new avatar presets, more TTS voices or engines, and real-world cases for the UX rules.
If a skill saved you time, a ⭐ helps other people find it.

## License

[MIT](LICENSE) © JoshLabs

---

**JoshLabs 官网 / Official site: [https://joshlabs.app](https://joshlabs.app)** · Built by [JoshLabs](https://joshlabs.app)
