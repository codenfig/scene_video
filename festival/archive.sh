#!/usr/bin/env bash
# Export video-only excerpts, leaving both earlier films unchanged.
set -euo pipefail
river=../Riverlight-82s.mp4; blossom=../Blossom-HD.mp4
[[ -f "$river" ]] || river=../Riverlight-full-web.mp4
[[ -f "$blossom" ]] || blossom=../Blossom-preview.mp4
mkdir -p Media
extract_segment(){
    ffmpeg -n -loglevel error -threads 3 -i "$1" -an -vf "trim=start_frame=$2:end_frame=$3,setpts=N/30/TB,scale=1280:720:flags=lanczos,setsar=1,format=yuv420p" -r 30 -bf 0 -threads 4 -c:v libx264 -maxrate 10M -bufsize 12M -preset veryfast -crf 16 -movflags +faststart "Media/$4.mp4"
}
extract_segment "$river" 0 840 Headwaters
extract_segment "$blossom" 840 1200 Blossom
extract_segment "$river" 1200 1650 Streets
ffmpeg -n -v error -ss 75.9 -threads 2 -i "$river" -an -frames:v 178 -r 30 -bf 0 -c:v libx264 -threads 3 -preset veryfast -crf 17 -maxrate 10M -bufsize 12M Media/Dusk.mp4
