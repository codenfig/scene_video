#!/usr/bin/env bash
set -euo pipefail
mkdir -p film
export LIBGL_ALWAYS_SOFTWARE="${LIBGL_ALWAYS_SOFTWARE:-1}" EGL_PLATFORM="${EGL_PLATFORM:-surfaceless}"
"${BLENDER:-blender}" -b Gathering.blend -t 9 --python-exit-code 1 -P playback.py -s 1651 -e 4515 -a
