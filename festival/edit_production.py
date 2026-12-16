"""Build an editable full-length 4K scene-strip project, with all source scenes appended.
Run with Gathering_Production.blend open after Riverlight.blend is present.
The original song is packed; source .blend files and previous movies stay unchanged.
"""
import bpy
import os
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
d=bpy.data
concert=bpy.context.scene
assert concert.get("cast_bake_full_timeline") and concert.get("natural_meadow_finish"), "Build the full production scene first."
out=Path(os.getenv("EDIT_OUTPUT",str(HERE/"Festival_Production.blend"))).resolve()
if out.exists() or out==Path(bpy.data.filepath).resolve():raise RuntimeError(f"Choose a new output: {out}")
song=Path(os.getenv("EDIT_SONG",str(HERE/"song.mp3"))).resolve()
if not song.is_file():raise FileNotFoundError(song)

def append_scene(path,env):
    if not path.is_file():raise FileNotFoundError(path)
    with d.libraries.load(str(path),link=False) as (src,dst):
        desired=os.getenv(env)
        if desired is None:
            if len(src.scenes)!=1:
                raise RuntimeError(f"Set {env} to one of {src.scenes!r}")
            desired=src.scenes[0]
        if desired not in src.scenes:raise RuntimeError(f"Scene {desired!r} not in {path}")
        dst.scenes=[desired]
    return dst.scenes[0]

blossom=append_scene(ROOT/"Blossom.blend","BLOSSOM_SCENE")
river=append_scene(ROOT/"Riverlight.blend","RIVERLIGHT_SCENE")
concert.name="03 • Meadow festival"
blossom.name="02 • Original Blossom"
river.name="01 • Original Riverlight"
for sc in (concert,blossom,river):
    if not sc.camera:raise RuntimeError(f"No active camera in {sc.name}")
    r=sc.render;r.engine="BLENDER_EEVEE_NEXT"
    r.resolution_x=3840;r.resolution_y=2160;r.resolution_percentage=100
    r.fps=30;r.fps_base=1.;r.use_sequencer=False
    sc.eevee.taa_render_samples=64
    sc.view_settings.view_transform="AgX"
    # Only the final edit owns audio. The original source files are untouched.
    if sc.sequence_editor:
        strips=sc.sequence_editor.sequences
        for strip in list(strips):
            if strip.type=="SOUND":strips.remove(strip)
edit=d.scenes.new("00 • The World Is Ours Today")
edit.frame_start=1;edit.frame_end=4693
r=edit.render;r.engine="BLENDER_EEVEE_NEXT";r.resolution_x=3840;r.resolution_y=2160
r.resolution_percentage=100;r.fps=30;r.fps_base=1.;r.use_sequencer=True
r.image_settings.file_format="FFMPEG";r.ffmpeg.format="MPEG4";r.ffmpeg.codec="H264"
r.ffmpeg.audio_codec="AAC";r.ffmpeg.audio_mixrate=48000;r.ffmpeg.audio_bitrate=320
r.filepath="//The-World-Is-Ours-Today-UHD";edit.view_settings.view_transform="AgX"
seq=edit.sequence_editor_create().sequences
shots=(("Headwaters",river,1,840,1),("Blossom",blossom,841,1200,841),
       ("Streets",river,1201,1650,1201),("Festival",concert,1651,4515,1651),
       ("Dusk",river,4516,4693,2278))
for n,sc,first,last,source_first in shots:
    source_last=source_first+last-first
    if not sc.frame_start<=source_first<=source_last<=sc.frame_end:
        raise RuntimeError(f"Source timeline too short for {n}: {sc.frame_start}–{sc.frame_end}")
    strip=seq.new_scene(n,sc,2,first-(source_first-sc.frame_start))
    strip.scene_input="CAMERA"
    strip.frame_offset_start=source_first-sc.frame_start
    strip.frame_offset_end=sc.frame_end-source_last
    if strip.frame_final_start!=first or strip.frame_final_end!=last+1:
        raise RuntimeError(f"Unexpected strip timing: {n}")
    edit.timeline_markers.new(n,frame=first)
for m in concert.timeline_markers:edit.timeline_markers.new(m.name,frame=m.frame)
track=seq.new_sound("The World Is Ours Today",str(song),1,1)
if abs(track.frame_final_duration-4693)>1:
    raise RuntimeError(f"Unexpected full-song duration: {track.frame_final_duration} frames")
track.volume=1
track.sound.pack()
# Scene strips are live 3D camera renders, not movie files.
bpy.context.window.scene=edit
edit.frame_set(2570)
for path in ("festival.py","retarget_cast.py","refine_meadow.py","production_uhd.py","edit_production.py"):
    file=HERE/path
    if file.is_file():d.texts.load(str(file),internal=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
print("FULL EDIT SAVED",out,flush=True)
