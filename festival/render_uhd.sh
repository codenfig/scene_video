#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BLENDER="${BLENDER:-blender}"
SOURCE="${1:-Gathering.blend}"
test -f "$SOURCE" || { echo "Missing source scene: $SOURCE" >&2; exit 1; }
export FRAME_DIR="${FRAME_DIR:-$PWD/frames_uhd}"
export SAMPLES="${SAMPLES:-64}"
"$BLENDER" -b "$SOURCE" --python-exit-code 1 -P render_uhd.py
