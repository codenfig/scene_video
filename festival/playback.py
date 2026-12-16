import bpy as b
import os
from pathlib import Path
s=b.context.scene
r=s.render
s.eevee.taa_render_samples=int(os.getenv('SAMPLES','1'))
s.eevee.use_shadows=False
s.eevee.use_raytracing=False
s.camera.data.dof.use_dof=False
r.use_motion_blur=False
r.resolution_percentage=100
r.resolution_x=1280;r.resolution_y=720
r.image_settings.file_format='JPEG';r.image_settings.quality=96
r.filepath='//film/f';r.use_overwrite=False;r.use_persistent_data=True
