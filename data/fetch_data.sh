#!/usr/bin/env bash
# Download the library into data/ from this repo's GitHub release: field_archive.db (289 MB),
# embeddings.f16.npy (68 MB) and embed_model/ (64 MB). Works on a laptop and on the Pi.
# Needs the gh CLI, logged in (gh auth login). Run once, online. Nothing here runs at runtime.
#   bash data/fetch_data.sh [tag]
set -euo pipefail
cd "$(dirname "$0")"
TAG="${1:-data-v2}"       # v1 = all-MiniLM-L6-v2 embeddings, v2 = bge-small-en-v1.5
DEST="${LIFEGPT_DATA_DIR:-$PWD}"     # tests point this somewhere else

gh release download "$TAG" -D "$DEST" --clobber \
  -p field_archive.db.gz -p embeddings.f16.npy -p embed_model.tar.gz -p SHA256SUMS
cd "$DEST"
shasum -a 256 -c SHA256SUMS
# the three files only work together: row i of the embeddings is chunk i+1 of this db
gunzip -c field_archive.db.gz > field_archive.db
rm -rf embed_model
tar -xzf embed_model.tar.gz
rm field_archive.db.gz embed_model.tar.gz SHA256SUMS
echo "library ready in $DEST ($TAG)"
