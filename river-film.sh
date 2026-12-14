#!/usr/bin/env bash
# Execute in the repository root, using a fresh full directory for a changed scene.
set -euo pipefail
BLENDER="${BLENDER:-blender}"
if [ ! -f Riverlight.blend ]; then
    "$BLENDER" -b Blossom.blend --python-exit-code 1 -P nature.py
fi
mkdir -p full
if [ "${1:-}" != "--encode-only" ]; then
    if [ ! -f current/f0600.jpg ]; then
        bash river-preview.sh
    fi
    cp current/f0[45][0-9][0-9].jpg current/f0600.jpg full/
    "$BLENDER" -b Riverlight.blend --python-exit-code 1 -P film.py -a
fi
python3 - <<'PY'
from pathlib import Path
for n in range(1,2461):
    path = Path(f'full/f{n:04d}.jpg')
    with path.open('rb') as image:
        if image.read(2) != b'\xff\xd8':
            raise ValueError(path)
        image.seek(-2,2)
        if image.read() != b'\xff\xd9':
            raise ValueError(path)
PY
ffmpeg -n -hide_banner -loglevel error -stats -xerror \
  -framerate 30 -start_number 1 -i full/f%04d.jpg -i full/music.mp3 -t 82 \
  -vf 'hqdn3d=6:5:7:5,eq=contrast=1.06:saturation=1.08:brightness=-0.013,fade=t=in:d=0.65,fade=t=out:st=80.5:d=1.5,format=yuv420p' \
  -af 'afade=t=out:st=79:d=3' -c:v libx264 -preset fast -crf 18 -maxrate 16M -bufsize 24M \
  -force_key_frames 14,28,40,53,62 -c:a aac -b:a 256k -movflags +faststart Riverlight-82s.mp4
