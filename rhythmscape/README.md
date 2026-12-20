# RhythmScape 0.1.1 • Festival

A Blender legacy add-on for the scene_video project. The stage is adapted from festival/festival.py. No music or video is distributed in this package.

1. Install FFmpeg locally. On Intel macOS with Homebrew use `brew install ffmpeg`. Restart Blender. NumPy ships with Blender.
2. Install the ZIP in Preferences → Add-ons → menu → Install from Disk. Enable RhythmScape. To build from source run `zip RhythmScape.zip rhythmscape/*.py rhythmscape/README.md` at repository root.
3. Save your work. In Object Mode press N in the 3D View and open RhythmScape. Select a local MP3, choose Analyze music and check the tempo. Enter a manual BPM if it locks to half or double time. Use music with a steady pulse.
4. For the flying birds, choose Riverflight-Festival.mp4 as the optional intro and leave six seconds and 720p selected. This reads only the opening picture. Keep that file available alongside your project. Without an intro the 3D festival covers the whole song at the selected resolution. Leave at least ten seconds for the concert.
5. Choose a new writable MP4 path. Try 720p and one sample first. Generate music video can block the interface while baking poses. Each run creates a new master and Festival scene. Save a new .blend after generation. The soundtrack is packed.
6. Preview the master in the Video Editing workspace. To inspect the editable 3D rigs switch to the Festival scene and use camera view. Return to the master, then Render Animation (Ctrl F12) for H.264/AAC with music. Check the output path before rerendering. Repeated renders to that path can overwrite it.

The estimator uses spectral onsets and a single tempo grid with local timing adjustments. It does not separate voices or identify lyrics or choruses. Thirteen camera shots scale to concert duration. The fixed ensemble includes five drummers and eight dancers, plus up to thirteen spectators. Higher samples reduce shimmer. Direct MP4 export is not resumable. No cloud services or third-party character add-ons are needed.
