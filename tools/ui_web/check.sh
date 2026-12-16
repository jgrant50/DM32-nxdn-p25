#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Jeff Gustafson
# The WebAssembly simulator against the native one (uiSimAll): the same scripts must give the same picture, pixel
# for pixel. Needs node and python3 with Pillow.
set -eu
cd "$(dirname "$0")"
FW=${FW:-../../build/current}
SIM=$FW/tests/host/uiSimAll
GEOM=240x320i10x5
make -s -C "$FW/tests/host" uiSimAll
./build.sh >/dev/null
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
fails=0
while IFS= read -r script; do
	node check.mjs out/ui_sim.wasm "$GEOM" "$script" "$tmp/w.rgb" >/dev/null
	"$SIM" --geom "$GEOM" --scale 1 --script "$script" --out "$tmp/n.png" >/dev/null
	if python3 -c "
import sys
from PIL import Image
sys.exit(0 if Image.open(sys.argv[1]).convert('RGB').tobytes() == open(sys.argv[2], 'rb').read() else 1)
" "$tmp/n.png" "$tmp/w.rgb"; then
		echo "ok    same picture: '$script'"
	else
		echo "FAIL  different picture: '$script'"
		fails=$((fails + 1))
	fi
done <<'SCRIPTS'

ok
ok 5 ok down down down
p25 nxdn dstar dlmode:p25 p25rx:1234567,100
p25 nxdn dstar dlmode:dstar dstarmessage:Hello_from_N0CALL
p25 nxdn dstar dlmode:m17 m17rx:N0CALL,ALL,0
p25 nxdn dstar t3 ok
p25 nxdn dstar dlmode:ysf ysfrx:N0CALL quick down ok
SCRIPTS
[ "$fails" -eq 0 ] && echo "ui_web: the page's simulator draws what the native simulator draws"
exit "$fails"
