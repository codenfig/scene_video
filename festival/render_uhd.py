"""Render a source scene at native UHD; run with Blender 4.5 LTS."""
import bpy
import os
from pathlib import Path

if bpy.app.version[:2] != (4, 5):
    raise RuntimeError("Blender 4.5 LTS required")
s = bpy.context.scene
r = s.render
if not s.camera:
    raise RuntimeError("Scene has no active camera")
r.engine = 'BLENDER_EEVEE_NEXT'
r.use_sequencer = False  # render the live 3D camera, not an archive movie strip
s.view_settings.view_transform = 'AgX'
r.resolution_x = 3840
r.resolution_y = 2160
r.resolution_percentage = 100
r.fps = 30
r.fps_base = 1.0
s.eevee.taa_render_samples = int(os.getenv("SAMPLES", "64"))
s.eevee.use_shadows = True
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGB'
r.use_overwrite = False
r.use_placeholder = False
out = Path(os.environ.get("FRAME_DIR", "frames_uhd")).resolve()
out.mkdir(parents=True, exist_ok=True)
start = int(os.getenv("FRAME_START", str(s.frame_start)))
end = int(os.getenv("FRAME_END", str(s.frame_end)))
if start < s.frame_start or end > s.frame_end or start > end:
    raise ValueError("Requested frame range outside source timeline")
for frame in range(start, end + 1):
    target = out / f"f{frame:06d}.png"
    if target.exists():
        with target.open("rb") as f:
            f.seek(0, 2)
            if f.tell() >= 45:
                f.seek(0)
                header = f.read(24)
                f.seek(-12, 2)
                if (header[:8] == b"\x89PNG\r\n\x1a\n"
                    and int.from_bytes(header[16:20], "big") == 3840
                    and int.from_bytes(header[20:24], "big") == 2160
                    and f.read() == b"\x00\x00\x00\x00IEND\xaeB\x60\x82"):
                    continue
    temp = out / f".f{frame:06d}.tmp.png"
    s.frame_set(frame)
    r.filepath = str(temp)
    bpy.ops.render.render(write_still=True)
    os.replace(temp, target)
