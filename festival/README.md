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
