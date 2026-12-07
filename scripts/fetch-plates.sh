#!/bin/zsh
# fetch-plates.sh: download the plates (the 3D shots and a film clip, 10 videos, ~190 MB) into plates/ and unpack them into
# assets/frames, so the film can be put together without rendering anything in Blender. PLATES_URL overrides the source.
cd ${0:A:h}/..; set -e
URL=${PLATES_URL:-https://github.com/realDerekNee/flowith-agents-film/releases/download/plates-v1/plates.zip}
mkdir -p plates out
curl -L --fail -o out/plates.zip "$URL"
unzip -q -o out/plates.zip -d plates && rm out/plates.zip
zsh scripts/unpack-plates.sh
