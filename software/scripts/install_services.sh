#!/usr/bin/env bash
# Install and start the two systemd services for the current user and this checkout.
#   bash software/scripts/install_services.sh ~/models/<model>.gguf
# Re-run it to switch models. Set LIFEGPT_UNIT_DIR to only write the unit files somewhere (dry run).
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
MODEL="${1:?usage: install_services.sh /path/to/model.gguf   (pick it with bench_llm.sh)}"
[ -f "$MODEL" ] || { echo "no such model file: $MODEL" >&2; exit 1; }
MODEL="$(cd "$(dirname "$MODEL")" && pwd)/$(basename "$MODEL")"
RUN_AS="$(id -un)"

OUT="${LIFEGPT_UNIT_DIR:-$(mktemp -d)}"
mkdir -p "$OUT"
for unit in llama-server lifegpt; do
  sed -e "s|@USER@|$RUN_AS|g" -e "s|@HOME@|$HOME|g" -e "s|@REPO@|$REPO|g" -e "s|@MODEL@|$MODEL|g" \
    "$REPO/software/systemd/$unit.service" > "$OUT/$unit.service"
done
if [ -n "${LIFEGPT_UNIT_DIR:-}" ]; then
  echo "unit files written to $OUT (not installed)"
  exit 0
fi

[ -x "$HOME/llama.cpp/build/bin/llama-server" ] || echo "warning: $HOME/llama.cpp/build/bin/llama-server is missing (run setup_pi.sh)" >&2
[ -f "$REPO/data/field_archive.db" ] || echo "warning: data/field_archive.db is missing, the screen will say 'No library'" >&2
sudo install -m 644 "$OUT/llama-server.service" "$OUT/lifegpt.service" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable llama-server lifegpt
sudo systemctl restart llama-server lifegpt
echo "running as $RUN_AS with $MODEL"
echo "logs: journalctl -u lifegpt -u llama-server -f"
