#!/usr/bin/env bash
# 建共享的 TTS 环境 ~/.venv-tts（多个项目共用，避免每个项目各装一个 1.5GB 的 venv）。
# 可重复执行：已存在就只补装/校验。变量：TTS_VENV 改位置，PYTHON 指定解释器。
set -euo pipefail

VENV="${TTS_VENV:-$HOME/.venv-tts}"
PY="${PYTHON:-}"

if [ "$(uname -s)" != "Darwin" ] || [ "$(uname -m)" != "arm64" ]; then
  echo "警告：mlx-audio 只在 Apple Silicon macOS 上跑，其他机器请改用 kokoro-onnx 或云 TTS。" >&2
fi

if [ -z "$PY" ]; then
  # 3.12 是已验证的版本（Unlearn English 的 .venv-tts 就是它）；找不到再退到别的 3.x。
  for c in /opt/homebrew/opt/python@3.12/bin/python3.12 python3.12 python3.13 python3.11 python3; do
    if command -v "$c" >/dev/null 2>&1; then PY="$c"; break; fi
  done
fi
[ -n "$PY" ] || { echo "找不到 python3，先 brew install python@3.12" >&2; exit 1; }

if [ ! -x "$VENV/bin/python" ]; then
  echo "→ 用 $PY 建 $VENV"
  "$PY" -m venv "$VENV"
fi

echo "→ 安装 mlx-audio + misaki[en,zh]（首次几分钟，约 1.5GB）"
"$VENV/bin/python" -m pip install -q --upgrade pip
"$VENV/bin/python" -m pip install -q "mlx-audio>=0.5.1" "misaki[en,zh]>=0.9.4"

echo "→ 预下载 Kokoro-82M 权重并合成一句测试（到 ~/.cache/huggingface，约 300MB）"
"$VENV/bin/python" - <<'PY'
from mlx_audio.tts.utils import load_model
m = load_model("prince-canuma/Kokoro-82M")
segs = list(m.generate(text="Local TTS is ready.", voice="am_puck", lang_code="a"))
print(f"Kokoro ready: sample_rate={m.sample_rate}, segments={len(segs)}")
PY

command -v afconvert >/dev/null || echo "警告：没有 afconvert（macOS 自带），只能输出 .wav" >&2
echo "OK: $VENV"
