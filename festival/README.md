# Current native-4K production workflow (Blender 4.5 LTS)

This branch now includes a new full-cast bake, natural meadow finishing pass, native-UHD render/assembly pipeline, and optional editable full-film project. The old Blossom and Riverlight movies and source files are **not overwritten**. The new UHD movie renders their original 3D scene ranges again instead of upscaling the archived low-resolution MP4s. Their appearance may differ slightly under EEVEE versus their earlier Cycles renders.

## 1. Build the new cast and meadow

Use the existing original `Gathering.blend`, `song.mp3`, and the four imported `assets/characters/source/Ch*_nonPBR.blend` libraries (Ch01, Ch02, Ch13, Ch37). Do not run the old `retarget_test.py` for production. From the repository root on macOS:

```sh
git pull --ff-only
cd festival
export BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
"$BLENDER" -b --factory-startup Gathering.blend --python-exit-code 1 -P retarget_cast.py
"$BLENDER" -b --factory-startup Gathering_Characters.blend --python-exit-code 1 -P refine_meadow.py
```

The scripts create `Gathering_Characters.blend`, its numerical joint-target report, and `Gathering_Production.blend`. Existing output files are not overwritten; rename/archive an earlier output before rebuilding. The cast uses the four supplied human models with 26 independent animated armatures and shared geometry/materials. The finishing pass adds instanced short and tall moving grass, a continuous mountain basin, distant forests and water shading. All original drum, camera, flag, petal, particle and beat-based motion is retained. Four model identities repeat across the cast; no extra faces or facial motion capture have been created.

## 2. Validate native EEVEE on your Mac

```sh
python3 production_uhd.py plan
python3 production_uhd.py render --first 2570 --last 2570 --samples 64
open production_uhd/festival/f002570.png
```

Review the drumming close-up and aerial shot as well if desired using final-film frames 2360 and 1760. The render manifest prevents mixing old frames, sources or settings with the updated frames. This is a strict, source-native 3840×2160, 30 fps EEVEE render. The development environment successfully baked the full new cast and finished meadow in Blender 4.3.2, but its EEVEE headless graphics initialization failed; visual checks used small CPU Cycles diagnostic renders only. The real UHD EEVEE render must be verified on Blender 4.5 LTS hardware.

## 3. Build an optional editable full-film project

```sh
python3 production_uhd.py edit
```

This creates `Festival_Production.blend` using appended live 3D scene strips and the full packed original soundtrack. If Riverlight.blend does not yet exist, the launcher regenerates it from Blossom.blend and nature.py. It does not use or modify the older MP4s. The scene-strip timing logic was tested with internal fixtures; the complete project requires the original local source scenes and song.

## 4. Render and assemble the entire movie

```sh
python3 production_uhd.py render --samples 64
python3 production_uhd.py assemble --samples 64
python3 production_uhd.py preview
```

You can interrupt rendering and resume with the same command. For smaller batches add `--first` and `--last` using **final film** frame numbers (1–4693). Never change samples in the same output directory; choose a different `--output-dir` for an alternate render. Assembly requires every native 4K frame and the original 156.432-second song. It uses a single H.264 encode at 30fps, AAC 48kHz 320kbps, with no audio trim, repetition, speed or pitch changes. The output is `production_uhd/The-World-Is-Ours-Today-UHD.mp4` and the optional smaller MP4 preview is made from that final movie.

Expect a multi-day 4K render on Intel Mac hardware and substantial free disk space. The old 720p workflows below are retained only for reference and earlier builds.

---

# The World Is Ours Today · Meadow Festival

For the editable ZIP edition, extract the entire folder and open **Festival.blend**. Keep **Media/** beside it. The soundtrack is packed in Blender. The four video excerpts are linked by relative path.

The first scene contains the full 4,693-frame edit. Use the scene selector to open the second scene and explore the 26 armatures, drumheads, cloth panels, scatter nodes, camera markers and effect curves. **Gathering.blend** is a standalone version of the concert scene. Both files were built with Blender 4.3.2 on Linux. The concert scene targets EEVEE, 3840 × 2160, 64 samples and AgX. It has not been tested with Blender 4.5 or Intel macOS.

| Timeline | Footage |
| --- | --- |
| 1–840 | Riverlight · valley and river |
| 841–1200 | Blossom Reach · river crossing |
| 1201–1650 | Riverlight · city |
| 1651–4515 | Meadow Festival · new EEVEE animation |
| 4516–4693 | Riverlight · sunset |

The city footage was rendered previously with Cycles. The full edit is 1280 × 720. New frames use software EEVEE, one sample, no motion blur, no depth of field and simplified contact shadows. The render preserves the original audio timeline with no time stretching. It uses the uploaded music under its original ownership.

## Rebuild

Run from this directory with Blender, FFmpeg, Python 3, NumPy and SciPy installed. In a repository checkout, run the following first to extract the packed soundtrack and prepare the earlier footage.

```sh
blender -b ../Blossom.blend --python-expr "import bpy,pathlib;pathlib.Path('song.mp3').write_bytes(bpy.data.sounds[0].packed_file.data)"
bash archive.sh
```

The archived ZIP already includes the soundtrack and the four excerpts. Use a separate working copy for a rebuild.

```sh
python3 beats.py song.mp3
blender -b --python-exit-code 1 -P festival.py
blender -b Gathering.blend --python-exit-code 1 -P edit.py
bash render.sh
bash assemble.sh
```

The render skips existing JPEGs. Move the film folder aside before changing animation or quality. Remove an incomplete last JPEG after interruption. For GPU rendering on macOS, set BLENDER to the app executable and remove the Linux software GL exports from the shell scripts. The original package includes beats.json, so audio analysis is optional. Poster frames can be rendered separately with bash posters.sh.

## Animation notes

The estimated beat grid is 110.75 BPM. The analyzer uses spectral change and recurring timbres to suggest musical landmarks. These are estimates, not labeled lyrics. Inverse kinematics is evaluated during generation and saved as bone animation. Jumps and spins are stylized and feet can slide. Expressions are modeled smiles. Fabric sway, flags, particle flight and drumhead response use animation curves. Color plumes are stylized meshes. There is no volumetric fluid or cloth simulation. Rendering the original clips again at higher resolution would require their separate source scenes.
