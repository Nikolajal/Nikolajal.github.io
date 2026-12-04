#!/usr/bin/env bash
# Regenerates the site's generated artwork: the page background (images/bg-tracks-*.svg) and the avatar
# (images/profile-*.svg).  The generators are seeded, so a rerun reproduces the committed files byte for byte.
#
#   scripts/art/build_art.sh [OUT_DIR]      default OUT_DIR: the repo's images/
#
# The PNG/ICO images (favicon, apple-touch-icon, og-card.png) are rasterised from these SVGs by build_rasters.py.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
out="${1:-$here/../../images}"
mkdir -p "$out"

# Page background: Signature palette, seed 7, 1600x1000.
python3 "$here/gen_band.py" --seed 7 --palette signature --mode dark --w 1600 --h 1000 \
  --base "#1A1C19" --wash-gain .78 --curve-gain .72 --mesh-gain .9 --out "$out/bg-tracks-dark.svg"
python3 "$here/gen_band.py" --seed 7 --palette signature --mode light --w 1600 --h 1000 \
  --wash-gain .9 --curve-gain .75 --mesh-gain .9 --out "$out/bg-tracks-light.svg"

# Avatar: concept A (event display), dark and light variants.
python3 "$here/gen_avatar.py" --concept A --seed 7 --out-dir "$out"
