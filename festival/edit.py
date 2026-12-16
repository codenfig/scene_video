"""Create the full-song edit with a live 3D scene strip and relative archive reels."""
import bpy as b
from pathlib import Path
d=b.data
concert=b.context.scene
concert.name='02 • Meadow performance'
concert.frame_start=1651;concert.frame_end=4515
concert.render.use_sequencer=False
music=concert.sequence_editor.sequences[0].sound
edit=d.scenes.new('01 • Full song edit')
edit.frame_start=1;edit.frame_end=4693
r=edit.render;r.resolution_percentage=100;r.resolution_x=1280;r.resolution_y=720;r.fps=30
r.engine='BLENDER_EEVEE_NEXT';r.use_sequencer=True
r.image_settings.file_format='FFMPEG';r.ffmpeg.format='MPEG4';r.ffmpeg.codec='H264';r.ffmpeg.audio_codec='AAC';r.ffmpeg.audio_mixrate=48000;r.ffmpeg.audio_bitrate=320;r.filepath='//Festival-Full'
edit.view_settings.view_transform='AgX';edit.view_settings.look='AgX - Medium High Contrast'
seq=edit.sequence_editor_create().sequences
for name,start,length in [('Headwaters',1,840),('Blossom',841,360),('Streets',1201,450),('Dusk',4516,178)]:
    clip=seq.new_movie(name,str(Path('Media',name+'.mp4').resolve()),2,start)
    assert clip.frame_duration==length,(name,clip.frame_duration)
    clip.filepath='//Media/'+name+'.mp4'
    edit.timeline_markers.new(name,frame=start)
live=seq.new_scene('Concert • live EEVEE',concert,2,1651)
live.scene_input='CAMERA'
track=seq.new_sound('The World Is Ours Today',str(Path('song.mp3').resolve()),1,1)
track.sound=music
track.volume=1
for m in concert.timeline_markers:edit.timeline_markers.new(m.name,frame=m.frame)
for x in sorted(seq,key=lambda x:x.frame_start):print(x.name,x.frame_final_start,x.frame_final_end)
b.context.window.scene=edit
for a in b.context.screen.areas:
    if a.type=='VIEW_3D':
        a.type='SEQUENCE_EDITOR'
        a.spaces.active.view_type='SEQUENCER_PREVIEW'
edit.frame_set(2600)
for p in ['festival.py','beats.py','edit.py','playback.py']:
    d.texts.load(str(Path(p).resolve()),internal=True)
b.ops.wm.save_as_mainfile(filepath=str(Path('Festival.blend').resolve()),compress=True)
