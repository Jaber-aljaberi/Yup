#!/usr/bin/env bash
# Sets up the Blender character/world pipeline. Usage: ./fetch_assets.sh <work dir outside the repo>
set -euo pipefail
W="${1:?work dir}"; mkdir -p "$W/mh" "$W/fonts"; cd "$W"
python3 -m venv venv && venv/bin/pip install -q bpy==5.3.1 numpy pillow
# MakeHuman base mesh and targets (CC0-1.0). Data only: nothing in the package is executed.
npm pack ara3d-data@1.4.0 --silent && tar xzf ara3d-data-1.4.0.tgz -C mh
# Sign lettering (SIL OFL 1.1).
venv/bin/pip install -q fonttools brotli
for f in lalezar aref-ruqaa; do npm pack "@fontsource/$f@5.3.1" --silent && mkdir -p "fonts/$f" && tar xzf "fontsource-$f-5.3.1.tgz" -C "fonts/$f"; done
venv/bin/python - <<'P'
import glob
from fontTools.ttLib import TTFont
for n in ("lalezar", "aref-ruqaa"):
    t = TTFont([f for f in glob.glob(f"fonts/{n}/**/*.woff2", recursive=True) if f"{n}-arabic-400" in f][0]); t.flavor = None; t.save(f"fonts/{n}.ttf")
P
echo "export MHDATA=$W/mh/package/assets FONTS=$W/fonts"
