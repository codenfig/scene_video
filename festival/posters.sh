#!/usr/bin/env bash
set -euo pipefail
export LIBGL_ALWAYS_SOFTWARE="${LIBGL_ALWAYS_SOFTWARE:-1}" EGL_PLATFORM="${EGL_PLATFORM:-surfaceless}"
"${BLENDER:-blender}" -b Gathering.blend -t 4 --python-exit-code 1 --python-expr "import bpy;s=bpy.context.scene;s.render.use_motion_blur=False;s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=97;s.render.filepath='//Festival-';s.eevee.taa_render_samples=8" -f 2570,2180
