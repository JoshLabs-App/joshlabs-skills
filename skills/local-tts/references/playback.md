# 打包、托管与播放

音频文件生成后，三件事：装多少进 App 包、剩下的放哪、运行时怎么播。以下是 Unlearn English 踩过一遍的结论，其他 Expo/网页 App 直接沿用。常见结构：

- Expo 播放：一个 `audio.ts` 封装 expo-av，先查本地表再查远程表
- Expo 两份 manifest：`audioManifest.ts`（本地 require 表）、`remoteAudioManifest.ts`（远程 URL 表）
- 网页播放：一个 `playAudio()`，按 manifest 取 URL

## 装多少进包

- 64kbps AAC 大约 8KB/秒。首章/首屏用得到的几十到上百句（1–3MB）打进包，保证首次体验不依赖网络；其余远程。
- 本地那份 manifest 是 `text → require('../assets/audio/xxx.m4a')`，由脚本从 JSON manifest 生成（RN 的 `require()` 不能拼字符串路径，只能编译期写死）。
- 远程那份 manifest 就是 `tts --manifest` 生成的 JSON 直接 `import`，1 万条约 1MB 文本，不算负担。
- 播放时先查本地表，查不到再查远程表拼 URL。

## 托管

- **必须支持 HTTP Range 请求（206）。** iOS AVPlayer 在线播放会先发 Range 请求，服务端回 200 全量就直接失败。Cloudflare R2、S3、任何对象存储都可以；**Cloudflare Pages 不行**（Unlearn English 起初放 Pages，iPhone 上全部加载失败，迁到 R2 才好）。
- R2 的 `pub-xxx.r2.dev` 开发域名有限速、不建议正式长期用，绑自定义域名后只需改 base URL 一行。
- 上传：建议用 `wrangler r2 object put` 或 rclone 写个同步脚本，只传 manifest 里引用到的文件。
- manifest 里存相对路径（如 `content/audio/x.m4a`），拼 URL 时再决定去掉哪一段前缀，这样网页版和 App 共用一份 manifest。

## Expo（expo-audio）播放要点

```ts
import { createAudioPlayer, setAudioModeAsync } from "expo-audio";
import { File, Paths } from "expo-file-system";

// 1. 会话只设一次：静音键下也能响；不抢别的 App 的声音。
await setAudioModeAsync({ playsInSilentMode: true, interruptionMode: "mixWithOthers" });

// 2. 远程 URL 先下载到 cache 目录再播（File.downloadFileAsync，idempotent），
//    同一 URL 的并发下载合并成一个 Promise；下载等待有超时（弱网 6s 左右），
//    超时就静音继续，下载在后台完成，下次播直接命中缓存。

// 3. 每次播放 new 一个 player，播完 release()。Android ExoPlayer 播到结尾后
//    对同一实例 seekTo(0)+play() 不可靠，复用会在第一次之后静音。
const player = createAudioPlayer(source, { keepAudioSessionActive: true });

// 4. 用递增 token 处理"上一句还没放完用户又点了下一句"：每次 play 记 token，
//    异步等待的每一步都检查 token 是否还是最新，不是就放弃。
// 5. 本地文件加载超时 2.5s，播放上限 8s；缺文件/坏文件都不阻塞流程。
```

`.m4a` 在 Expo 默认的 metro assetExts 里，`require()` 不需要额外配置。

## 网页播放

```js
const src = AUDIO_MANIFEST[text];
if (!src) return;
if (current) { current.pause(); current.currentTime = 0; }
const audio = new Audio(src);
current = audio;
audio.play().catch(() => {});   // 自动播放被拦截时静默
```

浏览器要求首次播放由用户手势触发；进入页面时先在任意点击里调一次 `audio.play()` 预热即可。
