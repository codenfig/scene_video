bl_info = {"name":"RhythmScape • MP3 to Music Video", "author":"scene_video",
           "version":(0,1,0), "blender":(4,3,0), "category":"Animation",
           "location":"3D View > Sidebar > RhythmScape"}
import bpy, os, shutil, subprocess, math
import numpy as np
from bpy.props import StringProperty, IntProperty, BoolProperty, EnumProperty
from . import stage


def analyse(path, override=0):
    exe = shutil.which("ffmpeg") or next((p for p in ("/usr/local/bin/ffmpeg",
        "/opt/homebrew/bin/ffmpeg","/opt/local/bin/ffmpeg") if os.path.isfile(p)), None)
    if not exe:
        raise ValueError("Install FFmpeg and restart Blender")
    raw = subprocess.run([exe,"-v","error","-nostdin","-i",path,"-vn","-ac","1",
                          "-ar","8000","-f","f32le","-"],capture_output=True,check=True).stdout
    audio = np.frombuffer(raw, dtype="<f4")
    end = math.ceil(len(audio)*30/8000)
    if end < 300:
        raise ValueError("Select at least ten seconds of music")
    # 10 ms hops, positive spectral flux and normalized tempo correlation.
    windows = np.lib.stride_tricks.sliding_window_view(audio,256)[::80]
    last = np.zeros(129)
    flux = []
    for start in range(0,len(windows),2048):
        spectrum = np.log1p(abs(np.fft.rfft(windows[start:start+2048]*np.hanning(256))))
        flux.extend(np.maximum(0,np.diff(spectrum,axis=0,prepend=last[None])).sum(axis=1))
        last = spectrum[-1]
    env = np.maximum(0,np.array(flux)-np.convolve(flux,np.ones(25)/25,'same'))
    if env.max() <= 1e-6:
        raise ValueError("No audible attacks detected")
    env /= env.max()
    lag = max(range(32,86),key=lambda n: np.sum(env[n:]*env[:-n]))
    period = 6000/override if override else lag
    if not override:
        candidates = np.linspace(lag-.8,lag+.8,81)
        def score(p):
            i = np.round(np.arange(1,9)*p).astype(int)
            return sum(np.mean(env[n:]*env[:-n]) for n in i)
        period = max(candidates,key=score)
    strength = np.convolve(env,np.hanning(11),'same')
    def ticks(phase):
        return np.arange(phase,len(env),period).astype(int)
    phase = max(range(round(period)),key=lambda p:strength[ticks(p)].sum())
    grid = []
    for t in ticks(phase):
        lo = max(0,t-5)
        hit = lo+np.argmax(env[lo:t+6])
        grid.append(1+round((int(hit)+1)*.3))
    return end,6000/period,grid


class Settings(bpy.types.PropertyGroup):
    song: StringProperty(name="Music",subtype='FILE_PATH')
    intro: StringProperty(name="Optional intro",subtype='FILE_PATH')
    seconds: IntProperty(name="Intro seconds",default=6,min=1,max=60)
    bpm: IntProperty(name="BPM (0 = auto)",default=0,min=0,max=200)
    crowd: IntProperty(name="Spectators",default=13,min=0,max=13)
    effects: BoolProperty(name="Color bursts",default=True)
    size: EnumProperty(name="Resolution",items=[(str(h),str(h)+'p','') for h in (720,1080,1440,2160)])
    samples: EnumProperty(name="EEVEE samples",items=[(str(i),str(i),'') for i in (1,4,16,64)],default='4')
    output: StringProperty(name="MP4",subtype='FILE_PATH',default=os.path.expanduser("~/RhythmScape.mp4"))
    result: StringProperty()


def strips(editor):
    return editor.strips if hasattr(editor,'strips') else editor.sequences


def generate(ctx, opts, path, end, bpm, grid):
    intro = os.path.abspath(bpy.path.abspath(opts.intro)) if opts.intro else None
    if intro and (not os.path.isfile(intro) or opts.size!='720'):
        raise ValueError("Use an existing intro clip and 720p. Clear intro for higher resolutions.")
    output = os.path.abspath(bpy.path.abspath(opts.output))
    if os.path.exists(output):
        raise ValueError("Choose a new output filename to preserve the previous render")
    if not output.lower().endswith('.mp4') or os.path.realpath(output) in [
            os.path.realpath(p) for p in (path,intro) if p]:
        raise ValueError("Choose a separate .mp4 output")
    original_scene = ctx.window.scene
    master = bpy.data.scenes.new("RhythmScape • Music video")
    concert = bpy.data.scenes.new("RhythmScape • Festival")
    try:
        for scene in (master,concert):
            scene.render.fps = 30
            scene.render.fps_base = 1
        master.frame_end = end
        seq = strips(master.sequence_editor_create())
        offset = 0
        if intro:
            clip = seq.new_movie("Opening flight",intro,2,1)
            if abs(clip.fps-30)>.01:
                raise ValueError("Choose a 30 fps intro")
            offset = min(clip.frame_duration,opts.seconds*30)
            if end-offset<300:
                raise ValueError("Leave 10 seconds for the festival")
            clip.frame_final_duration = offset
            clip.transform.scale_x = clip.transform.scale_y = max(
                1280/clip.elements[0].orig_width,720/clip.elements[0].orig_height)
        ctx.window.scene = concert
        stage.build(concert,[x-offset for x in grid if x>offset],end-offset,opts.crowd,opts.effects)
        for scene in (concert,master):
            r = scene.render
            r.engine = 'BLENDER_EEVEE_NEXT'
            r.resolution_y = int(opts.size)
            r.resolution_x = int(opts.size)*16//9
            r.resolution_percentage = 100
            scene.eevee.taa_render_samples = int(opts.samples)
        master.view_settings.view_transform = 'Standard'
        music = seq.new_sound("Original music",path,1,1)
        music.sound.pack()
        seq.new_scene("Live festival",concert,2,offset+1)
        for m in concert.timeline_markers:
            master.timeline_markers.new(m.name,frame=m.frame+offset)
        master["estimated_bpm"] = float(bpm)
        master["beat_frames"] = grid
        r = master.render
        r.use_sequencer = True
        r.image_settings.file_format = 'FFMPEG'
        r.ffmpeg.format = 'MPEG4'
        r.ffmpeg.codec = 'H264'
        r.ffmpeg.audio_codec = 'AAC'
        r.ffmpeg.audio_mixrate = 48000
        r.ffmpeg.audio_bitrate = 320
        r.ffmpeg.constant_rate_factor = 'HIGH'
        r.filepath = output
        ctx.window.scene = master
        master.frame_set(1)
        return master
    except Exception:
        ctx.window.scene = original_scene
        bpy.data.scenes.remove(master)
        bpy.data.scenes.remove(concert)
        raise


class Build(bpy.types.Operator):
    bl_idname = "rhythmscape.generate"
    bl_label = "Generate music video"
    analyze_only: BoolProperty(default=False)
    def execute(self,ctx):
        opts = ctx.window_manager.rhythmscape
        try:
            path = os.path.abspath(bpy.path.abspath(opts.song))
            if not os.path.isfile(path):
                raise ValueError("Choose an MP3 first")
            if 0 < opts.bpm < 60:
                raise ValueError("Use 60–200 BPM or 0 for automatic")
            end,bpm,grid = analyse(path,opts.bpm)
            opts.result = f"{bpm:.1f} BPM • {end} frames • {len(grid)} beats"
            if not self.analyze_only:
                generate(ctx,opts,path,end,bpm,grid)
            self.report({'INFO'},opts.result)
            return {'FINISHED'}
        except Exception as exc:
            import traceback
            traceback.print_exc()
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}


class Panel(bpy.types.Panel):
    bl_idname = "RHYTHMSCAPE_PT_music"
    bl_label = "RhythmScape"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'RhythmScape'
    def draw(self,ctx):
        ui = self.layout
        o = ctx.window_manager.rhythmscape
        ui.prop(o,'song')
        ui.prop(o,'bpm')
        ui.operator(Build.bl_idname,text="Analyze music",icon='SOUND').analyze_only=True
        if o.result: ui.label(text=o.result)
        ui.prop(o,'intro')
        if o.intro: ui.prop(o,'seconds')
        for key in ('crowd','effects','size','samples','output'):
            ui.prop(o,key)
        ui.operator(Build.bl_idname,icon='ARMATURE_DATA')
        if "beat_frames" in ctx.scene:
            ui.operator("render.render",text="Render MP4",icon='RENDER_ANIMATION').animation=True


classes = (Settings,Build,Panel)
def register():
    for cls in classes: bpy.utils.register_class(cls)
    bpy.types.WindowManager.rhythmscape = bpy.props.PointerProperty(type=Settings)

def unregister():
    del bpy.types.WindowManager.rhythmscape
    for cls in reversed(classes): bpy.utils.unregister_class(cls)
