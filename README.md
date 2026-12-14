# Blossom Reach

## Riverlight edition

[Watch or download the complete Riverlight film](https://github.com/codenfig/scene_video/raw/refs/heads/main/Riverlight-full-web.mp4) · 82 seconds · 30 fps · 1280 × 720 · AAC audio

The GitHub copy is compressed for download. Run `bash river-film.sh` in a fresh checkout with Blender, Python 3 and FFmpeg installed to generate a higher-bitrate copy. Keep the original project alongside the scripts. The film uses four samples per pixel for frames 421–600 and one sample elsewhere, with noise reduction during encoding. Some grain and flicker remain. This is a native 720p render. The editable scene retains UHD settings.

For the full scene, run `blender -b Blossom.blend --python-exit-code 1 -P nature.py` to generate Riverlight.blend with the original packed audio.

[Watch the six-second motion test](https://github.com/codenfig/scene_video/raw/refs/heads/main/Riverlight-web.mp4) · [Native UHD still](Flight-0485.jpg)

![Riverlight](Flight-0485.jpg)

This revision adds instanced fir trees, branching flowering trees with individual leaves, a deforming river surface, two layers of procedural clouds, and gulls with animated wings. The clip covers frames 421–600 at native 1280 × 720. The full revised project retains the original 82-second timeline. The sky uses a procedural shader and the river uses travelling waves.

Build the revised editable project from the included Blender file. Run from the repository root with Blender 4.3.2.

```sh
blender -b Blossom.blend --python-exit-code 1 -P nature.py
bash river-preview.sh
```

The first command writes Riverlight.blend. The second uses FFmpeg and the packed music to produce Riverlight.mp4. Move any previous current directory and video aside before changing the scene. For a native UHD sequence use the native.py commands below with Riverlight.blend.

## Original edition

An 82-second animated journey from an evergreen valley to a waterfront city. Pink orchards, a stone arcade, spring water and brass details connect the landscape to the downtown streets.

[Watch or download the 82-second MP4](https://github.com/codenfig/scene_video/raw/refs/heads/main/Blossom-preview.mp4) · 720p upscaled preview with audio

![River and blossom promenade](Blossom-0978.jpg)

[Download the editable project](https://github.com/codenfig/scene_video/raw/refs/heads/main/Blossom.blend) · [Boulevard still](Blossom-1725.jpg) · [Sunset still](Blossom-2430.jpg)

| Start | Shot |
| --- | --- |
| 00:00 | Headwaters |
| 00:14 | The spring |
| 00:28 | Spans |
| 00:40 | Glass canyon |
| 00:53 | Boulevard |
| 01:02 | Sundown |

## Native UHD

[River at 12 samples](Native-0978.jpg) · [Sunset at 4 samples](Native-2430.jpg)

These stills were rendered directly at 3840 × 2160. The downloadable movie remains an upscaled preview.

From the project directory, use the following commands to test one frame, complete the sequence and encode with FFmpeg. On macOS replace `blender` with `/Applications/Blender.app/Contents/MacOS/Blender` if needed.

```sh
blender -b Blossom.blend --python-exit-code 1 -P native.py -- --first 978 --last 978
blender -b Blossom.blend --python-exit-code 1 -P native.py
blender -b Blossom.blend --python-exit-code 1 -P native.py -- --encode
```

The default is 12 samples per pixel. Use the same `--samples` value for rendering and encoding. Each project hash and sample count gets its own directory. Completed JPEG frames survive interruptions. Keep several GB free for the sequence and MP4. The encoder requires all 2,460 frames, the packed song and FFmpeg with libx264.

## Render a preview

With the supplied project and FFmpeg installed, run `bash preview.sh`. On macOS you can set the Blender executable explicitly.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender bash preview.sh
```

The preview renders 2,460 individual frames at 576 × 324, applies noise reduction and a color grade, then scales to UHD. It uses the first 82 seconds of the packed MP3 with a three-second fade. This pass favors speed and can show grain or flicker. The project itself retains 3840 × 2160 render settings.

The script skips existing JPEGs. Move the preview directory aside after editing the scene to avoid mixing versions. The script requires the packed soundtrack.

## Build from source

Run from the repository root in a fresh Blender process. The script resets the current scene. It uses Blender's bundled Python and Cycles. Tested with Blender 4.3.2 on Linux.

```sh
blender --background --factory-startup --python-exit-code 1 --python blossom.py
```

Open `Blossom.blend` and use the markers to navigate the six shots. For a still at frame 980 run

```sh
blender -b Blossom.blend -o //bridge -F PNG -f 980
```

For the complete animation use `blender -b Blossom.blend -a`. The project targets UHD at 30 fps. Reduce the resolution percentage before testing on a laptop.

## Production notes

The scene uses procedural geometry, linked meshes, cyclic animation curves and animated shader noise. Water and foliage motion are artistic approximations. The figures and vehicles are simplified. No third-party add-ons are required. Blender 4.5 and Intel Mac performance have not been verified.

The soundtrack is “The World Is Ours Today”, supplied for this project. Place a single MP3 under `upload/` before building to pack it into the scene. The generator also supports a silent build. No music redistribution license is granted by this repository.
