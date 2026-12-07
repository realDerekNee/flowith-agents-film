#!/bin/zsh
# fetch-plates.sh: download the rendered plates (the 3D shots as JPEG frames, ~820 MB) into assets/frames, so the film can be
# put together without rendering anything in Blender. PLATES_URL overrides where they come from.
cd ${0:A:h}/..; set -e
URL=${PLATES_URL:-https://github.com/realDerekNee/flowith-agents-film/releases/download/plates-v1/plates.zip}
mkdir -p assets/frames out
curl -L --fail -o out/plates.zip "$URL"
unzip -q -o out/plates.zip -d assets/frames && rm out/plates.zip
ls assets/frames
