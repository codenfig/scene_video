import bpy as b
from pathlib import Path
s=b.context.scene
r=s.render
r.resolution_x=1280
r.resolution_y=720
r.resolution_percentage=100
r.image_settings.file_format='JPEG'
r.image_settings.quality=96
r.filepath='//full/f'
r.use_overwrite=False
s.cycles.samples=1
s.cycles.max_bounces=1
s.cycles.filter_width=1.2
Path("full/music.mp3").write_bytes(b.data.sounds[0].packed_file.data)
# Keep a single glossy bounce for the river. Reduce facade speckle in this pass.
glass=b.data.materials.get("Curtain glass")
if glass:
    for n in glass.node_tree.nodes:
        if n.type=="MIX_SHADER" and not n.inputs[0].is_linked:
            n.inputs[0].default_value=.045
