# Blossom Reach

An 82-second animated journey from an evergreen valley to a waterfront city. Pink orchards, a stone arcade, spring water and brass details connect the landscape to the downtown streets.

## Build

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
