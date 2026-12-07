#!/bin/bash
# setup.sh: run once on a fresh render machine — Blender 5.3 (checked against its sha256) and ffmpeg
set -euo pipefail
cd ~
B=blender-5.3.0-linux-x64
if [ ! -x $B/blender ]; then
  curl -sSfLO https://download.blender.org/release/Blender5.3/$B.tar.xz
  echo "dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05  $B.tar.xz" | sha256sum -c --quiet
  tar xf $B.tar.xz && rm $B.tar.xz
fi
sudo apt-get update -qq && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq ffmpeg rsync libxi6 libxkbcommon0 libsm6 libxrender1 libxxf86vm1 libxfixes3 libgl1 libegl1 > /dev/null
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
$B/blender -b --python-expr "import bpy; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); print('OPTIX', [d.name for d in p.devices if d.type == 'OPTIX'])" 2>&1 | grep OPTIX
