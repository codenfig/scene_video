#!/usr/bin/env bash
set -euo pipefail
# The sequence contains 840 + 360 + 450 + 2865 + 178 frames.
python3 - <<'PY'
from pathlib import Path
for i in range(1651,4516):
    p=Path(f'film/f{i:04}.jpg')
    with p.open('rb') as fp:
        if fp.read(2)!=b'\xff\xd8':raise ValueError(p)
        fp.seek(-2,2)
        if fp.read()!=b'\xff\xd9':raise ValueError(p)
PY
ffmpeg -n -nostdin -v error -stats -xerror -i Media/Headwaters.mp4 -i Media/Blossom.mp4 \
 -i Media/Streets.mp4 -framerate 30 -start_number 1651 -i film/f%04d.jpg -i Media/Dusk.mp4 -i song.mp3 \
 -filter_complex "[0:v]setpts=N/(30*TB)[a];[1:v]setpts=N/(30*TB)[b];[2:v]setpts=N/(30*TB)[c];[3:v]format=yuv420p,setsar=1,setpts=N/(30*TB)[d];[4:v]setpts=N/(30*TB)[e];[a][b][c][d][e]concat=n=5:v=1:a=0,setpts=N/(30*TB),format=yuv420p[v]" \
 -map '[v]' -map 5:a:0 -map_metadata -1 -metadata title='The World Is Ours Today • Meadow Festival' \
 -c:v libx264 -r 30 -preset fast -crf 17 -maxrate 15M -bufsize 20M -c:a aac -b:a 320k -ar 48000 -movflags +faststart Meadow-Festival.mp4
ffmpeg -n -v error -i Meadow-Festival.mp4 -vf scale=854:480:flags=lanczos -c:v libx264 -preset fast -crf 24 -maxrate 1600k -bufsize 2400k -c:a aac -b:a 160k -movflags +faststart Meadow-Preview.mp4
