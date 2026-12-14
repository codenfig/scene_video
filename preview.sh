#!/usr/bin/env bash
# Run from the repository root. Use a fresh directory after changing the scene.
set -euo pipefail
BLENDER="${BLENDER:-blender}"
mkdir -p preview
"$BLENDER" -b Blossom.blend --python-exit-code 1 --python-expr "
import bpy
from pathlib import Path
scene = bpy.context.scene
scene.cycles.samples = 1
scene.cycles.max_bounces = 1
scene.render.use_motion_blur = False
scene.render.resolution_percentage = 15
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 97
scene.render.filepath = '//preview/f'
scene.render.use_overwrite = False
Path('preview/music.mp3').write_bytes(bpy.data.sounds[0].packed_file.data)
" -a
ffmpeg -nostdin -hide_banner -loglevel error -stats -threads 2 -framerate 30 -start_number 1 -i preview/f%04d.jpg -i preview/music.mp3 -vf "hqdn3d=7:6:9:7,eq=contrast=1.13:saturation=1.16:brightness=-0.025,fade=in:d=0.7,fade=out:st=80.5:d=1.5,scale=3840:2160:flags=bicubic:out_color_matrix=bt709,format=yuv420p" -filter_threads 2 -c:v libx264 -threads 4 -preset veryfast -crf 24 -maxrate 8M -bufsize 16M -colorspace bt709 -color_primaries bt709 -color_trc bt709 -af 'atrim=duration=82,afade=t=out:st=79:d=3' -c:a aac -b:a 256k -movflags +faststart -n preview/Blossom.mp4
