#!/usr/bin/env bash
# lifegpt: one-time setup on Raspberry Pi OS Lite 64-bit (Bookworm), Raspberry Pi 4 4GB.
# Run as your normal user (any name, not root) from the repo root:  bash software/scripts/setup_pi.sh
# Takes ~30-60 min (llama.cpp + whisper.cpp builds). Needs internet once.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$HOME"

echo "== apt packages"
sudo apt-get update
# libcurl4-openssl-dev: some llama.cpp versions refuse to configure without libcurl headers
sudo apt-get install -y git cmake build-essential python3-venv python3-dev \
  python3-lgpio python3-spidev alsa-utils fonts-dejavu-core libopenblas-dev curl libcurl4-openssl-dev

echo "== enable SPI (screen)"
sudo raspi-config nonint do_spi 0

echo "== python venv"
python3 -m venv --system-site-packages "$REPO/.venv"
"$REPO/.venv/bin/pip" install -U pip
"$REPO/.venv/bin/pip" install -r "$REPO/software/requirements.txt"

echo "== llama.cpp"
[ -d llama.cpp ] || git clone --depth 1 https://github.com/ggml-org/llama.cpp
cmake -S llama.cpp -B llama.cpp/build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON
cmake --build llama.cpp/build -j4 --target llama-server llama-bench llama-cli

echo "== whisper.cpp + tiny.en"
[ -d whisper.cpp ] || git clone --depth 1 https://github.com/ggml-org/whisper.cpp
cmake -S whisper.cpp -B whisper.cpp/build -DCMAKE_BUILD_TYPE=Release
cmake --build whisper.cpp/build -j4 --target whisper-cli
bash whisper.cpp/models/download-ggml-model.sh tiny.en
bash whisper.cpp/models/download-ggml-model.sh base.en   # optional, more accurate

echo "== query-embedding model (87 MB, into data/embed_model, so vector search works offline later)"
"$REPO/.venv/bin/python" "$REPO/data/search.py" --fetch-model \
  || echo "!! could not fetch it. Keyword search still works; retry later with: .venv/bin/python data/search.py --fetch-model"

echo "== models dir"
mkdir -p "$HOME/models"
cat <<'MSG'

Next steps (manual, on purpose):
 1. Download 2-3 candidate GGUF Q4_K_M instruct models (0.5B, 1B, 1.5B class) into ~/models
    from Hugging Face, then benchmark:  bash software/scripts/bench_llm.sh
 2. Put the library in place:  gunzip -c field_archive.db.gz > data/field_archive.db
    (optional) copy embeddings.f16.npy into data/ after building it on your laptop
 3. Wire per hardware/WIRING.md, then run the tests in software/scripts/
 4. Install and start both services with the model you picked:
      bash software/scripts/install_services.sh ~/models/<model>.gguf
MSG
