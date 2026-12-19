"""Resumable native-UHD production using original 3D scenes and the new cast.
No old MP4 is upscaled, modified, or used as a render source.
Commands: plan, edit, render, assemble, preview.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from fractions import Fraction

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
TOTAL=4693
FPS=30
SIZE=(3840,2160)
# Preserve the existing edit's selected source ranges, including its
# old sunset (archive.sh used 75.9 seconds = zero-based frame 2277).
SHOTS=(
    ("headwaters","Riverlight.blend",1,840,1),
    ("blossom","Blossom.blend",841,1200,841),
    ("streets","Riverlight.blend",1201,1650,1201),
    ("festival","Gathering_Production.blend",1651,4515,1651),
    ("dusk","Riverlight.blend",4516,4693,2278),
)

def call(args,**kwargs):
    return subprocess.run([str(x) for x in args],check=True,**kwargs)

def probe(path):
    proc=call(["ffprobe","-v","error","-show_streams","-show_format","-of","json",path],
              capture_output=True,text=True)
    return json.loads(proc.stdout)

def digest(path):
    with path.open("rb") as f:
        h=hashlib.sha256()
        for chunk in iter(lambda:f.read(4*1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def source_path(name):
    return (HERE if name=="Gathering_Production.blend" else ROOT)/name

def image_path(directory,f):
    return directory/f"f{f:06d}.png"

def complete(path):
    try:
        with path.open("rb") as f:
            header=f.read(24)
            if header[:8]!=b"\x89PNG\r\n\x1a\n" or header[12:16]!=b"IHDR":return False
            if (int.from_bytes(header[16:20],"big"),int.from_bytes(header[20:24],"big"))!=SIZE:return False
            f.seek(-12,2)
            return f.read()==b"\x00\x00\x00\x00IEND\xaeB\x60\x82"
    except (OSError,ValueError):return False

def verify_song(path):
    p=probe(path)
    streams=[s for s in p["streams"] if s["codec_type"]=="audio"]
    if not streams:raise RuntimeError(f"No audio stream: {path}")
    duration=float(p["format"]["duration"])
    if abs(duration-TOTAL/FPS)>1/FPS:
        raise RuntimeError(f"Expected the complete 156.432-second song; found {duration}s")
    return duration

def provenance(directory,source,samples,create=False):
    path=directory/"render-manifest.json"
    expected={"source":source.name,"sha256":digest(source),"engine":"BLENDER_EEVEE_NEXT",
              "blender":"4.5","width":SIZE[0],"height":SIZE[1],"fps":FPS,"samples":samples,
              "renderer_sha256":digest(HERE/"render_uhd.py")}
    if path.exists():
        if json.loads(path.read_text())!=expected:
            raise RuntimeError(f"Render settings or source changed: {directory}. Choose a fresh --output-dir.")
    elif create:
        directory.mkdir(parents=True,exist_ok=True)
        if any(directory.glob("f*.png")):
            raise RuntimeError(f"Untracked existing frames: {directory}. Choose a fresh output directory.")
        path.write_text(json.dumps(expected,indent=2))
    else: raise RuntimeError(f"Missing manifest: {path}")

def blender_command(blender,source,*args):
    return [blender,"-b","--factory-startup",source,"--python-exit-code","1",*args]

def check_cast(blender,source):
    expression=("import bpy; s=bpy.context.scene; "
                "assert s.get('cast_bake_full_timeline') and s.get('cast_bake_count')==26 "
                "and s.get('cast_bake_start')==1651 and s.get('cast_bake_end')==4515 and s.get('natural_meadow_finish'), "
                "'Run retarget_cast.py and refine_meadow.py first'; "
                "assert bpy.app.version[:2]==(4,5), 'Blender 4.5 LTS required'")
    call(blender_command(blender,source,"--python-expr",expression),cwd=HERE)

def prepare_river(blender):
    if not source_path("Riverlight.blend").exists():
        blossom=source_path("Blossom.blend")
        if not blossom.exists():raise FileNotFoundError(blossom)
        call(blender_command(blender,blossom,"-P",ROOT/"nature.py"),cwd=ROOT)

def remaining_runs(first,last,folders):
    """Contiguous source-frame ranges not complete in any approved directory."""
    start=None
    for f in range(first,last+1):
        missing=not any(complete(image_path(folder,f)) for folder in folders)
        if missing and start is None:start=f
        elif not missing and start is not None:
            yield start,f-1
            start=None
    if start is not None:yield start,last

def festival_directory(root,festival_samples):
    return root/f"festival-s{festival_samples}"

def verify_existing_folder(folder,source,samples):
    if folder.exists() and ((folder/"render-manifest.json").exists()
                           or any(folder.glob("f*.png"))):
        provenance(folder,source,samples)
        return True
    return False

def render(args,root):
    ranges=[shot for shot in SHOTS if shot[2]<=args.last and shot[3]>=args.first]
    if any(s[1]=="Riverlight.blend" for s in ranges):prepare_river(args.blender)
    for name,filename,first,last,src_first in ranges:
        source=source_path(filename)
        if not source.is_file(): raise FileNotFoundError(source)
        if name=="festival":check_cast(args.blender,source)
        directory=root/name
        lo=max(first,args.first); hi=min(last,args.last)
        a=src_first+lo-first;b=src_first+hi-first
        samples=args.samples
        if name=="festival" and args.festival_samples is not None:
            fast=festival_directory(root,args.festival_samples)
            folders=[]
            if verify_existing_folder(directory,source,samples):folders.append(directory)
            if verify_existing_folder(fast,source,args.festival_samples):folders.append(fast)
            runs=list(remaining_runs(a,b,folders))
            if not runs:
                print(f"{name}: all requested frames already complete",flush=True)
                continue
            directory=fast
            samples=args.festival_samples
        else:
            runs=[(a,b)]
        provenance(directory,source,samples,create=True)
        for x,y in runs:
            print(f"{name}: movie {x-src_first+first}–{y-src_first+first}, source {x}–{y}, {samples} samples",flush=True)
            env=dict(os.environ,FRAME_START=str(x),FRAME_END=str(y),SAMPLES=str(samples),FRAME_DIR=str(directory))
            call(blender_command(args.blender,source,"-P",HERE/"render_uhd.py"),cwd=HERE,env=env)

def ordered_frames(root,samples,check_provenance=True,festival_samples=None):
    for name,filename,first,last,src_first in SHOTS:
        folder=root/name
        folders=[folder]
        if name=="festival" and festival_samples is not None:
            fast=festival_directory(root,festival_samples)
            if check_provenance:
                folders=[]
                if verify_existing_folder(folder,source_path(filename),samples):folders.append(folder)
                if verify_existing_folder(fast,source_path(filename),festival_samples):folders.append(fast)
            else:folders.append(fast)
        elif check_provenance:
            provenance(folder,source_path(filename),samples)
        for movie in range(first,last+1):
            f=src_first+movie-first
            frame=next((image_path(d,f) for d in folders if complete(image_path(d,f))),None)
            if frame is None:
                raise RuntimeError(f"Missing/incomplete native UHD frame {movie}: {image_path(folder,f)}")
            yield movie,frame

def assemble(args,root):
    song=Path(args.song).resolve()
    expected_duration=verify_song(song)
    movie=root/"The-World-Is-Ours-Today-UHD.mp4"
    partial=root/".The-World-Is-Ours-Today-UHD.partial.mp4"
    if movie.exists() or partial.exists():
        raise FileExistsError(f"Output or partial file exists; not overwriting: {movie}")
    frames=list(ordered_frames(root,args.samples,festival_samples=args.festival_samples))
    if len(frames)!=TOTAL or [n for n,_ in frames]!=list(range(1,TOTAL+1)):
        raise RuntimeError("The edit is not a continuous 4693-frame timeline.")
    # Symlinks cost almost no disk space and avoid lossily encoding segments
    # before concatenation. Existing renders stay in their resumable folders.
    with tempfile.TemporaryDirectory(prefix="timeline-",dir=root) as tmp:
        staging=Path(tmp)
        for f,path in frames:(staging/f"f{f:06d}.png").symlink_to(path)
        call(["ffmpeg","-n","-nostdin","-v","error","-stats","-xerror",
            "-framerate",str(FPS),"-start_number","1","-i",staging/"f%06d.png",
            "-i",song,"-map","0:v:0","-map","1:a:0","-map_metadata","-1",
            "-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p",
            "-r",str(FPS),"-c:a","aac","-b:a","320k","-ar","48000",
            "-movflags","+faststart",partial])
    result=probe(partial)
    v=next(s for s in result["streams"] if s["codec_type"]=="video")
    a=next(s for s in result["streams"] if s["codec_type"]=="audio")
    if ((v["width"],v["height"])!=SIZE or v["codec_name"]!="h264"
            or Fraction(v["avg_frame_rate"])!=FPS or int(v.get("nb_frames",0))!=TOTAL
            or a["codec_name"]!="aac" or int(a["sample_rate"])!=48000
            or abs(float(a["duration"])-expected_duration)>1/FPS):
        raise RuntimeError(f"Output failed verification; inspect {partial}")
    partial.rename(movie)
    print("Verified movie:",movie,flush=True)

def preview(root):
    src=root/"The-World-Is-Ours-Today-UHD.mp4"
    out=root/"The-World-Is-Ours-Today-Preview.mp4"
    call(["ffmpeg","-n","-nostdin","-v","error","-stats","-i",src,
          "-vf","scale=960:540:flags=lanczos","-c:v","libx264","-preset","fast",
          "-crf","24","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k",
          "-movflags","+faststart",out])
    print("Preview:",out)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=("plan","edit","render","assemble","preview"))
    p.add_argument("--blender",default=os.getenv("BLENDER","blender"))
    p.add_argument("--output-dir",default=str(HERE/"production_uhd"))
    p.add_argument("--song",default=str(HERE/"song.mp3"))
    p.add_argument("--samples",type=int,choices=range(64,129),default=64,metavar="64–128")
    p.add_argument("--festival-samples",type=int,choices=(16,24,32,48),default=None,
                   help="Opt in to faster native-UHD festival frames; retain valid existing full-quality frames. Use the same option for assembly.")
    p.add_argument("--first",type=int,default=1)
    p.add_argument("--last",type=int,default=TOTAL)
    args=p.parse_args()
    if not 1<=args.first<=args.last<=TOTAL:p.error("Movie frames must be between 1 and 4693.")
    root=Path(args.output_dir).expanduser().resolve()
    if args.command=="plan":
        for name,source,first,last,src_first in SHOTS:
            print(f"{first:4d}–{last:4d}  {name:11s}  {source:30s} {src_first:4d}–{src_first+last-first:4d}")
        print(f"{TOTAL} frames, {TOTAL/FPS:.3f}s, {SIZE[0]}×{SIZE[1]}, {FPS} fps.")
    elif args.command=="edit":
        song=Path(args.song).resolve()
        verify_song(song)
        prepare_river(args.blender)
        cast=source_path("Gathering_Production.blend")
        check_cast(args.blender,cast)
        call(blender_command(args.blender,cast,"-P",HERE/"edit_production.py"),
             cwd=HERE,env=dict(os.environ,EDIT_SONG=str(song)))
    elif args.command=="render":
        root.mkdir(parents=True,exist_ok=True);render(args,root)
    elif args.command=="assemble":assemble(args,root)
    else:preview(root)

if __name__=="__main__":main()
