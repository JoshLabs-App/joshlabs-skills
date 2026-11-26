#!/usr/bin/env python3
"""批量文字转配音：Kokoro-82M（mlx-audio）本地合成，模型只加载一次。

单句：   tts --text "Hello." --voice bm_george --out hello.m4a
批量：   tts --jobs lines.jsonl --out-dir content/audio --manifest content/audio-manifest.json --manifest-base .
试听：   tts --audition b --text "Nice to meet you." --out-dir /tmp/voices   （某语言全部音色各念一遍）
列音色： tts --list-voices

JSONL 每行一个对象：
  {"text": "Hello.", "voice": "bm_george", "lang": "b", "out": "hello.m4a", "speed": 1.0, "key": "Hello."}
  text   必填
  voice  可省 → --voice（默认 am_puck）
  lang   可省 → 按 voice 首字母推断（a 美英 b 英英 e 西 f 法 h 印地 i 意 j 日 p 葡 z 中）
  out    可省 → <out-dir>/<slug(text)-md5[:8]>.m4a；相对路径相对 --out-dir
  speed  可省 → --speed（默认 1.0）
  key    manifest 里的键，可省 → text（text 改成读法时用它保住原文）

输出文件已存在就跳过（--force 重做）。扩展名 .m4a 走 afconvert（macOS 自带，AAC），.wav 直接写。
manifest 是 {key: 相对 --manifest-base 的路径}，合并进已有 JSON。
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# jieba（中文分词）默认往 stderr 打 DEBUG，torch 有个跟我们无关的 FutureWarning；都静掉，进度输出才看得清。
import logging
import warnings
logging.getLogger("jieba").setLevel(logging.WARNING)
warnings.filterwarnings("ignore", category=FutureWarning)

MODEL = os.environ.get("TTS_MODEL", "prince-canuma/Kokoro-82M")

# Kokoro v1.0 自带音色（首字母=语言，第二字母 f/m=女/男）。
KNOWN_VOICES = {
    "a": ["af_alloy", "af_aoede", "af_bella", "af_heart", "af_jessica", "af_kore", "af_nicole", "af_nova",
          "af_river", "af_sarah", "af_sky", "am_adam", "am_echo", "am_eric", "am_fenrir", "am_liam",
          "am_michael", "am_onyx", "am_puck", "am_santa"],
    "b": ["bf_alice", "bf_emma", "bf_isabella", "bf_lily", "bm_daniel", "bm_fable", "bm_george", "bm_lewis"],
    "e": ["ef_dora", "em_alex", "em_santa"],
    "f": ["ff_siwis"],
    "h": ["hf_alpha", "hf_beta", "hm_omega", "hm_psi"],
    "i": ["if_sara", "im_nicola"],
    "j": ["jf_alpha", "jf_gongitsune", "jf_nezumi", "jf_tebukuro", "jm_kumo"],
    "p": ["pf_dora", "pm_alex", "pm_santa"],
    "z": ["zf_xiaobei", "zf_xiaoni", "zf_xiaoxiao", "zf_xiaoyi", "zm_yunjian", "zm_yunxi", "zm_yunxia", "zm_yunyang"],
}
LANG_NAMES = {"a": "American English", "b": "British English", "e": "Spanish", "f": "French", "h": "Hindi",
              "i": "Italian", "j": "Japanese (需 misaki[ja])", "p": "Portuguese", "z": "Mandarin"}


def slugify(text: str) -> str:
    # 跟 Unlearn English 的 generate-audio.mjs 同一套规则，文件名跨项目、跨脚本一致。
    base = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40]
    digest = hashlib.md5(text.encode("utf-8")).hexdigest()[:8]
    return f"{base or 'line'}-{digest}"


def infer_lang(voice: str) -> str:
    return voice[0] if voice and voice[0] in KNOWN_VOICES else "a"


def iter_jobs(args):
    if args.audition:
        lang = args.audition
        if lang not in KNOWN_VOICES:
            sys.exit(f"--audition 只接受语言字母 {' '.join(KNOWN_VOICES)}")
        text = args.text or "Hello, nice to meet you. How are you today?"
        for v in KNOWN_VOICES[lang]:
            yield {"text": text, "voice": v, "lang": lang, "out": f"{v}.m4a", "key": v}
        return
    if args.text:
        yield {"text": args.text, "voice": args.voice, "lang": args.lang, "out": args.out, "speed": args.speed}
        return
    if not args.jobs:
        sys.exit("要么 --text，要么 --jobs <file.jsonl|->，要么 --audition <lang>")
    src = sys.stdin if args.jobs == "-" else open(args.jobs, encoding="utf-8")
    for n, line in enumerate(src, 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            job = json.loads(line)
        except json.JSONDecodeError as e:
            sys.exit(f"jobs 第 {n} 行不是合法 JSON：{e}")
        if not isinstance(job, dict) or not job.get("text"):
            sys.exit(f"jobs 第 {n} 行缺 text")
        yield job


def resolve(job, args):
    text = job["text"]
    voice = job.get("voice") or args.voice
    lang = job.get("lang") or args.lang or infer_lang(voice)
    speed = float(job.get("speed") or args.speed)
    out = job.get("out")
    ext = "wav" if args.format == "wav" else "m4a"
    if not out:
        out = f"{slugify(text)}.{ext}"
    out_path = Path(out)
    if not out_path.is_absolute():
        out_path = Path(args.out_dir) / out_path
    return {"text": text, "voice": voice, "lang": lang, "speed": speed,
            "out": out_path.resolve(), "key": job.get("key") or text}


def write_audio(model, job, bitrate):
    import numpy as np
    import mlx.core as mx
    from mlx_audio.audio_io import write as audio_write

    segs = [r.audio for r in model.generate(text=job["text"], voice=job["voice"],
                                            speed=job["speed"], lang_code=job["lang"])]
    if not segs:
        raise RuntimeError("模型没有产出音频")
    audio = mx.concatenate(segs, axis=0) if len(segs) > 1 else segs[0]
    out: Path = job["out"]
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() == ".wav":
        audio_write(str(out), np.array(audio), model.sample_rate, format="wav")
        return
    fd, tmp_wav = tempfile.mkstemp(suffix=".wav", dir=out.parent)
    os.close(fd)
    try:
        audio_write(tmp_wav, np.array(audio), model.sample_rate, format="wav")
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", str(bitrate), tmp_wav, str(out)],
                       check=True, capture_output=True)
    finally:
        try:
            os.unlink(tmp_wav)
        except FileNotFoundError:
            pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--text", help="单句文本（配合 --out），或 --audition 用的试听句")
    ap.add_argument("--jobs", help="JSONL 文件路径，- 表示 stdin")
    ap.add_argument("--audition", metavar="LANG", help="把该语言全部音色各念一遍到 --out-dir")
    ap.add_argument("--out", help="单句输出文件（.m4a 或 .wav）")
    ap.add_argument("--out-dir", default=".", help="批量输出目录（默认当前目录）")
    ap.add_argument("--voice", default="am_puck", help="默认音色（默认 am_puck）")
    ap.add_argument("--lang", help="默认语言代码；不给就按音色首字母推断")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--format", choices=["m4a", "wav"], default="m4a", help="自动命名时的格式（默认 m4a）")
    ap.add_argument("--bitrate", type=int, default=64000, help="AAC 码率（默认 64000）")
    ap.add_argument("--manifest", help="写 {key: 相对路径} 的 JSON，合并进已有文件")
    ap.add_argument("--manifest-base", help="manifest 里路径相对的目录（默认 manifest 所在目录）")
    ap.add_argument("--force", action="store_true", help="已存在的也重新合成")
    ap.add_argument("--dry-run", action="store_true", help="只列出会生成什么，不合成")
    ap.add_argument("--list-voices", action="store_true")
    args = ap.parse_args()

    if args.list_voices:
        for lang, voices in KNOWN_VOICES.items():
            print(f"{lang}  {LANG_NAMES[lang]}")
            print("   " + "  ".join(voices))
        return

    jobs = [resolve(j, args) for j in iter_jobs(args)]
    if not jobs:
        sys.exit("没有任何任务")

    todo = [j for j in jobs if args.force or not j["out"].exists()]
    print(f"共 {len(jobs)} 条，需合成 {len(todo)} 条，已存在 {len(jobs) - len(todo)} 条", flush=True)
    if args.dry_run:
        for j in todo:
            print(f"  [{j['voice']}] {j['text'][:60]!r} → {j['out']}")
        return

    manifest_path = Path(args.manifest).resolve() if args.manifest else None
    manifest_base = Path(args.manifest_base).resolve() if args.manifest_base else (
        manifest_path.parent if manifest_path else None)

    model = None
    failed = []
    t0 = time.time()
    if todo:
        from mlx_audio.tts.utils import load_model
        model = load_model(MODEL)
        try:  # jieba 在 import 时把自己的 logger 强设成 DEBUG，只能在它之后再压下去
            import jieba
            jieba.setLogLevel(logging.WARNING)
        except ImportError:
            pass
    for i, j in enumerate(todo, 1):
        try:
            write_audio(model, j, args.bitrate)
            print(f"✓ {i}/{len(todo)} [{j['voice']}] {j['text'][:70]}", flush=True)
        except Exception as e:  # 一句失败不拖累整批
            failed.append((j, e))
            print(f"✗ {i}/{len(todo)} [{j['voice']}] {j['text'][:70]}  ← {e}", flush=True)

    if manifest_path:
        existing = {}
        if manifest_path.exists():
            try:
                existing = json.loads(manifest_path.read_text("utf-8"))
            except json.JSONDecodeError:
                print(f"警告：{manifest_path} 不是合法 JSON，将被覆盖", file=sys.stderr)
        for j in jobs:
            if j["out"].exists():
                existing[j["key"]] = os.path.relpath(j["out"], manifest_base)
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", "utf-8")
        print(f"manifest → {manifest_path}（{len(existing)} 条）")

    print(f"完成：合成 {len(todo) - len(failed)}，失败 {len(failed)}，跳过 {len(jobs) - len(todo)}，"
          f"用时 {time.time() - t0:.1f}s")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
