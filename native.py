"""Run inside Blender with Blossom.blend open. See README.md for commands."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys

import bpy

parser = argparse.ArgumentParser()
parser.add_argument("--first", type=int, default=1)
parser.add_argument("--last", type=int, default=2460)
parser.add_argument("--samples", type=int, default=12)
parser.add_argument("--encode", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
if not 1 <= args.first <= args.last <= 2460 or args.samples < 1:
    parser.error("Use frames 1 through 2460 and a positive sample count")

project = Path(bpy.data.filepath)
key = hashlib.sha256(project.read_bytes()).hexdigest()[:12]
out = project.parent / f"native-{key}-{args.samples}spp"
out.mkdir(exist_ok=True)
scene = bpy.context.scene
scene.cycles.samples = args.samples
render = scene.render
render.resolution_x, render.resolution_y = 3840, 2160
render.resolution_percentage = 100
render.image_settings.file_format = "JPEG"
render.image_settings.quality = 96
render.use_file_extension = True
render.use_overwrite = True
print("Frame directory", out, flush=True)


def complete(path):
    if not path.exists() or path.stat().st_size < 4:
        return False
    with path.open("rb") as image:
        if image.read(2) != b"\xff\xd8":
            return False
        image.seek(-2, 2)
        return image.read() == b"\xff\xd9"


if args.encode:
    missing = [n for n in range(1, 2461) if not complete(out / f"{n:04}.jpg")]
    if missing:
        raise RuntimeError(f"{len(missing)} frames missing or incomplete. First is {missing[0]}")
    music = out / "score.mp3"
    music.write_bytes(bpy.data.sounds[0].packed_file.data)
    subprocess.run([
        "ffmpeg", "-n", "-framerate", "30", "-start_number", "1",
        "-i", str(out / "%04d.jpg"), "-i", str(music), "-t", "82",
        "-vf", "fade=in:d=0.7,fade=out:st=80.5:d=1.5,format=yuv420p",
        "-af", "afade=t=out:st=79:d=3", "-c:v", "libx264",
        "-preset", "fast", "-crf", "17", "-c:a", "aac", "-b:a", "256k",
        "-movflags", "+faststart", str(out / "Blossom-native.mp4")
    ], check=True)
else:
    for n in range(args.first, args.last + 1):
        target = out / f"{n:04}.jpg"
        if complete(target):
            continue
        temp = out / f"{n:04}.partial.jpg"
        scene.frame_set(n)
        render.filepath = str(temp)
        bpy.ops.render.render(write_still=True)
        if not complete(temp):
            raise RuntimeError(f"Frame {n} did not finish")
        temp.replace(target)
