#!/usr/bin/env bash
# Kinobo mic test: records 5 s at 16 kHz mono, plays it back (if you have audio out), transcribes it.
set -euo pipefail
arecord -l
CARD=$(arecord -l | awk '/USB/ {gsub(":","",$2); print $2; exit}')
CARD=${CARD:-1}
echo "using card $CARD  (set audio.device: \"plughw:$CARD,0\" in config.yaml)"
echo "speak for 5 seconds..."
arecord -D "plughw:$CARD,0" -f S16_LE -r 16000 -c 1 -d 5 /tmp/mic_test.wav
aplay /tmp/mic_test.wav || true
"$HOME/whisper.cpp/build/bin/whisper-cli" -m "$HOME/whisper.cpp/models/ggml-tiny.en.bin" -f /tmp/mic_test.wav -nt -l en -t 4
echo "too quiet? run: alsamixer -c $CARD  (F4, raise Capture)"
