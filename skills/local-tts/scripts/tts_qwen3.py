#!/usr/bin/env python3
"""Qwen3-TTS 批量配音（通用版，任何 App 都能用）。mlx-audio 本地跑，模型只加载一次，按批并行解码。
实测（M5 Pro，模型预热后，同样 16 条）：逐条 3.1 秒/条，批 8 是 1.9 倍，批 16 是 2.6 倍。

用法：
  tts_qwen3.py --jobs lines.jsonl --out-dir out/ [--batch 16] [--format m4a|mp3] [--bitrate 64000] [--force]

JSONL 每行一个对象：
  {"text": "Hello.", "voice": "ryan", "instruct": "Warm and calm.", "out": "hello.m4a"}
  {"text": "你好。", "voice": "vivian", "lang": "chinese"}
  {"text": "Next, please.", "ref": "voices/clerk.wav", "ref_text": "参考音里念的原文"}
  text      必填
  voice     内置音色（CustomVoice 模型）：serena vivian uncle_fu ryan aiden eric dylan ono_anna sohee；
            英语能用的是 ryan / aiden 男、vivian / serena 女；中文 vivian / serena / uncle_fu / eric / dylan 都行
  instruct  可省；语气指令，如 "Warm, reverent, unhurried scripture reading."
  ref / ref_text  克隆：用 Base 模型按参考音（3–10 秒 wav）出声；同一参考音的条目自动合成一批
  lang      可省，默认 auto；建议英文写 english、中文写 chinese
  tempo     可省，默认 1.0；变速用 ffmpeg atempo（Qwen3 自己的 speed 参数还不支持）
  temperature 可省，默认 0.9（mlx-audio 默认值）。同一把嗓子逐句飘、短句忽然情绪拉满，
            就往下调：英文克隆 0.6、中文 0.4 是榴莲英语实测过的稳定值。一批共用一个值。
  out       可省 → <out-dir>/<slug(text)-md5[:8]>.<format>

规则：
  - 已存在的输出跳过（--force 重做），中断后重跑即续跑。
  - 每条按（文本|音色|指令|语速）哈希缓存 wav 在 <out-dir>/.cache/，改音色或文本才重算。
  - 超长保护：音频秒数 > 0.9 + 0.55×词数 视为多念或跑飞，最多重试 4 次（后两次去掉 instruct），取最短。
  - 写文件先写临时名再原子改名，两个进程同时跑同一批也不会互相踩。但两个 Qwen3 任务会抢 GPU，各慢一半，别同时跑。
  - 多人对话：Qwen3 一次只能一个音色，也不输出时间点。要多人就一句一条、各带 voice，再自己拼；
    整段一次生成切不回句子。
"""
import argparse, hashlib, json, os, re, subprocess, sys, time, warnings
import numpy as np
warnings.filterwarnings("ignore")
SR = 24000
DEFAULT_TEMP = 0.9   # mlx-audio 的默认值，不改，免得影响已有项目的缓存
CUSTOM = os.environ.get("TTS_QWEN3_CUSTOM", "mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-bf16")
BASE = os.environ.get("TTS_QWEN3_BASE", "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16")

def slugify(text):
    base = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40]
    return f"{base or 'line'}-{hashlib.md5(text.encode()).hexdigest()[:8]}"

def wav_write(path, a):
    from scipy.io import wavfile
    wavfile.write(path, SR, np.clip(a, -1, 1).astype(np.float32))

def wav_read(path):
    from scipy.io import wavfile
    sr, a = wavfile.read(path)
    if a.ndim > 1: a = a.mean(axis=1)
    if a.dtype == np.int16: a = a.astype(np.float32) / 32768.0
    return a.astype(np.float32), sr

def trim(a, thresh=0.01, pad=0.08):
    idx = np.where(np.abs(a) > thresh)[0]
    if len(idx) == 0: return a
    return a[max(0, idx[0] - int(SR * pad)): min(len(a), idx[-1] + int(SR * pad))]

def normalize(a, target_rms, max_gain=3.0):
    """按响度（RMS）统一到同一目标电平。

    同一把嗓子，祈使句、短促反应词常被念得特别响——榴莲英语实测同一课里最响的句子
    是最轻的两倍。逐句去修没有尽头，统一拉平最省事。
    ⚠️ 必须按 RMS，不能按峰值：峰值归一不改变「这句听着更用力」的感觉，
    榴莲那边抄错成峰值归一，因为不影响时长，校验查不出来，是逐课比对 RMS 才抓到的。
    """
    rms = float(np.sqrt(np.mean(a.astype(np.float64) ** 2))) if len(a) else 0.0
    if rms < 1e-6: return a
    return np.clip(a * min(target_rms / rms, max_gain), -1, 1).astype(np.float32)

def lufs_of(path):
    """整段感知响度（EBU R128 的 integrated loudness）。测不出来返回 None。"""
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", r.stderr)
    if not m: return None
    v = float(m[-1])
    return None if v < -70 or v != v else v

def normalize_lufs(a, target, tmp_wav, max_gain=3.0):
    """按感知响度拉平。

    比 RMS 更贴耳朵：同样的 RMS，音高亮的句子听着就是更响——第 1 节 RMS 拉平之后
    各句 LUFS 仍然差 2.5 dB，最亮那句正是听感上「突然大声」的那句。
    只加固定增益，不做压缩：短句上 loudnorm 的动态处理会把语调压变形。
    测不出来（太短、几乎全静音）就退回 RMS 归一，不让它失败。
    """
    wav_write(tmp_wav, a)
    cur = lufs_of(tmp_wav)
    if cur is None:
        return normalize(a, 10 ** (target / 20.0) * 2.0, max_gain)
    return np.clip(a * min(10 ** ((target - cur) / 20.0), max_gain), -1, 1).astype(np.float32)

def max_seconds(text):
    # 英文按词、中文按两字一词一起算：中英混排（中文讲解里夹英文短语）只数空格会把整段中文当成几个词，全部误判超长
    n = len(re.findall(r"[A-Za-z][A-Za-z'’-]*|\d+", text)) + len(re.findall(r"[\u4e00-\u9fff]", text)) / 2
    return 0.9 + 0.55 * max(1, n)

_models = {}
def model(kind):
    if kind not in _models:
        from mlx_audio.tts.utils import load_model
        _models[kind] = load_model(CUSTOM if kind == "custom" else BASE)
    return _models[kind]

def encode(wav, out, fmt, bitrate):
    tmp = out + f".{os.getpid()}.tmp.{fmt}"
    if fmt == "mp3":
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-codec:a", "libmp3lame", "-b:a", f"{bitrate//1000}k", tmp], check=True)
    else:
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", str(bitrate), wav, tmp], check=True)
    os.replace(tmp, out)

def key_of(j):
    return hashlib.sha1(f"qwen3|{j['text']}|{j.get('voice','')}|{j.get('ref','')}|{j.get('instruct','')}|{j.get('lang','auto')}|{j.get('tempo',1.0)}|{j.get('temperature',DEFAULT_TEMP)}".encode()).hexdigest()

def run_group(jobs, B, use_instruct):
    """同类条目成批：内置音色一批可混多个 voice；克隆一批共用一个 ref。返回 {key: audio}"""
    out = {}
    for i in range(0, len(jobs), B):
        ch = jobs[i:i+B]
        ins = [(j.get("instruct") or None) if use_instruct else None for j in ch]
        # temperature 决定同一把嗓子逐句飘多少。默认 0.9 采样随机性大，短句时而平淡时而夸张，
        # 听起来像换了个人、或者情绪突然拉满；榴莲英语实测同一旁白 5 句基频跳了 105Hz，
        # 降到 0.4 只跳 34Hz。克隆音色尤其吃这个，所以按条可调。
        temp = float(ch[0].get("temperature", DEFAULT_TEMP))
        if "ref" in ch[0]:
            # 克隆分支不能带 instruct：mlx-audio 会直接抛
            # 「batch reference cloning does not support instructs」。
            # 单条的 generate() 倒是支持，但那要一句一调，慢二十倍，不值得。
            # 克隆音色的语气只有两个把手：参考音本身，和这里的 temperature。
            gen = model("base").batch_generate(texts=[j["text"] for j in ch], ref_audio=ch[0]["ref"], ref_text=ch[0].get("ref_text", ""),
                                               temperature=temp, lang_code=ch[0].get("lang", "auto"))
        else:
            gen = model("custom").batch_generate(texts=[j["text"] for j in ch], voices=[j["voice"] for j in ch],
                                                 instructs=ins, temperature=temp, lang_code=ch[0].get("lang", "auto"))
        for r in gen:
            out[key_of(ch[r.sequence_idx])] = trim(np.array(r.audio, dtype=np.float32).reshape(-1))
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", required=True); ap.add_argument("--out-dir", required=True)
    ap.add_argument("--batch", type=int, default=16); ap.add_argument("--format", choices=["m4a", "mp3"], default="m4a")
    ap.add_argument("--bitrate", type=int, default=64000); ap.add_argument("--force", action="store_true")
    ap.add_argument("--normalize-rms", type=float, default=0.0,
                    help="统一响度到这个 RMS（0.1 是常用值）。默认 0 不做，老项目行为不变。")
    ap.add_argument("--normalize-lufs", type=float, default=None,
                    help="按感知响度（EBU R128）统一到这个 LUFS，如 -19。比 --normalize-rms 更贴耳朵，两者只能用一个。")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True); cache = os.path.join(a.out_dir, ".cache"); os.makedirs(cache, exist_ok=True)
    jobs = []
    with (sys.stdin if a.jobs == "-" else open(a.jobs, encoding="utf-8")) as f:
        for line in f:
            if not line.strip(): continue
            j = json.loads(line); j.setdefault("out", slugify(j["text"]) + "." + a.format)
            if not os.path.isabs(j["out"]): j["out"] = os.path.join(a.out_dir, j["out"])
            if "voice" not in j and "ref" not in j: j["voice"] = "serena"
            jobs.append(j)
    if a.limit: jobs = jobs[:a.limit]
    todo = [j for j in jobs if a.force or not os.path.exists(j["out"])]
    print(f"共 {len(jobs)} 条，需合成 {len(todo)} 条，批大小 {a.batch}", flush=True)
    if not todo: return
    t0 = time.time(); best = {}; pending = [j for j in todo if not os.path.exists(os.path.join(cache, key_of(j) + ".wav"))]
    for attempt in range(4):
        groups = {}
        # 一批共用一个 temperature（batch_generate 只收一个），所以它也得进分组键
        for j in pending:
            t = float(j.get("temperature", DEFAULT_TEMP))
            k = ("ref", j["ref"], j.get("lang","auto"), t) if "ref" in j else ("custom", j.get("lang","auto"), t)
            groups.setdefault(k, []).append(j)
        got = {}
        for _, js in groups.items(): got.update(run_group(js, a.batch, use_instruct=attempt < 2))
        nxt = []
        for j in pending:
            k = key_of(j); au = got.get(k)
            if au is None: nxt.append(j); continue
            if k not in best or len(au) < len(best[k]): best[k] = au
            if len(au) / SR > max_seconds(j["text"]): nxt.append(j)
        for j in pending:
            if j not in nxt: wav_write(os.path.join(cache, key_of(j) + ".wav"), best[key_of(j)])
        print(f"  第 {attempt+1} 轮：完成 {len(pending)-len(nxt)}，超长待重试 {len(nxt)}，累计 {time.time()-t0:.0f} 秒", flush=True)
        pending = nxt
        if not pending: break
    for j in pending:
        print(f"  WARN 四次仍超长，取最短：「{j['text'][:40]}」"); wav_write(os.path.join(cache, key_of(j) + ".wav"), best[key_of(j)])
    for j in todo:
        cw = os.path.join(cache, key_of(j) + ".wav"); tempo = float(j.get("tempo", 1.0))
        if a.normalize_lufs is not None:
            nw = cw + f".{os.getpid()}.norm.wav"
            au, _ = wav_read(cw)
            wav_write(nw, normalize_lufs(au, a.normalize_lufs, cw + f".{os.getpid()}.meas.wav"))
            for junk in (cw + f".{os.getpid()}.meas.wav",):
                if os.path.exists(junk): os.remove(junk)
            src = nw
        elif a.normalize_rms > 0:
            # 在缓存之外单独落一份，缓存里始终留未归一的原始音频：
            # 改归一目标不该让四千句重新合成一遍。
            nw = cw + f".{os.getpid()}.norm.wav"
            au, _ = wav_read(cw); wav_write(nw, normalize(au, a.normalize_rms))
            src = nw
        else:
            src = None
        cw = src or cw
        if abs(tempo - 1.0) > 1e-3:
            tw = cw + f".{os.getpid()}.tempo.wav"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", cw, "-filter:a", f"atempo={tempo}", "-ar", str(SR), tw], check=True)
            encode(tw, j["out"], a.format, a.bitrate); os.remove(tw)
        else:
            encode(cw, j["out"], a.format, a.bitrate)
        if src: os.remove(src)
    dt = time.time() - t0
    print(f"OK {len(todo)} 条，{dt:.0f} 秒，平均 {dt/len(todo):.2f} 秒/条 → {a.out_dir}", flush=True)

if __name__ == "__main__":
    main()
