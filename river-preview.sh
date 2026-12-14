#!/usr/bin/env bash
# Run from the project root. The original Blossom.blend stays untouched.
set -euo pipefail
BLENDER="${BLENDER:-blender}"
if [ ! -f Riverlight.blend ]; then
    "$BLENDER" -b Blossom.blend --python-exit-code 1 -P nature.py
fi
mkdir -p current
"$BLENDER" -b Riverlight.blend --python-exit-code 1 --python-expr "
import bpy
from pathlib import Path
s = bpy.context.scene
s.render.image_settings.file_format = 'JPEG'
s.render.image_settings.quality = 98
s.render.filepath = '//current/f'
s.render.resolution_x = 1280
s.render.resolution_y = 720
s.render.resolution_percentage = 100
s.cycles.samples = 4
s.render.use_overwrite = False
Path('current/music.mp3').write_bytes(bpy.data.sounds[0].packed_file.data)
" -s 421 -e 600 -a
ffmpeg -n -nostdin -hide_banner -loglevel error -framerate 30 -start_number 421 \
  -i current/f%04d.jpg -ss 14 -i current/music.mp3 -t 6 \
  -vf "hqdn3d=3:2.6:4:3,eq=contrast=1.065:saturation=1.08:brightness=-0.016,format=yuv420p" \
  -c:v libx264 -preset fast -crf 15 -af "afade=t=in:d=0.15,afade=t=out:st=5.45:d=0.55" \
  -c:a aac -b:a 224k -movflags +faststart Riverlight.mp4
