#!/usr/bin/env bash
# Benchmark every GGUF in ~/models on this Pi. Pick the model with the best tg (tokens/s) that still
# gives sane answers. Target: >= 3 tok/s generation for a 1B Q4 model on a Pi 4.
set -euo pipefail
BENCH="$HOME/llama.cpp/build/bin/llama-bench"
echo "temp before: $(vcgencmd measure_temp)"
for m in "$HOME"/models/*.gguf; do
  echo "== $m"
  "$BENCH" -m "$m" -t 4 -p 400 -n 90 -r 2
done
echo "temp after: $(vcgencmd measure_temp)  throttled: $(vcgencmd get_throttled)"
