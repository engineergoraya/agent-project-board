#!/bin/bash
# Builds docs/Agent-Project-Board-Presentation.pdf from slides.html + docs/screenshots/.
# Needs only macOS `sips` and Google Chrome (both free).
set -euo pipefail
cd "$(dirname "$0")"
SRC=../screenshots
mkdir -p img
# name  crop-height crop-width offset-y offset-x   (0 0 0 0 = no crop)
while read -r name h w y x; do
  in="$SRC/${name%-term}.png"; out="img/$name.jpg"   # "X-term" = a second crop of X
  tmp="$(mktemp -t slide).png"
  if [ "$h" = 0 ]; then cp "$in" "$tmp"; else sips -c "$h" "$w" --cropOffset "$y" "$x" "$in" --out "$tmp" >/dev/null; fi
  sips -Z 1800 -s format jpeg -s formatOptions 78 "$tmp" --out "$out" >/dev/null
  rm -f "$tmp"
done <<'LIST'
A2-board-empty 300 2694 140 330
A3-agent-builder 1700 1250 230 1070
A4-agent-reviewer 1700 1250 230 1070
B1a 330 2390 110 0
B2a 0 0 0 0
B3a 330 2390 110 0
B3b 0 0 0 0
B4b 0 0 0 0
B5a 420 2380 80 0
B5b 0 0 0 0
B5c 1640 1880 320 570
B7a 420 2380 80 0
B7b 0 0 0 0
B8a 400 1484 70 900
B8b 1580 2520 384 235
B8c 0 0 0 0
C2-git-audit 0 0 0 0
C3-dashboard 1790 1000 168 1180
C4-watch 0 0 0 0
LIST
cp ../../vault/assets/avatars/*.svg img/
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
"$CHROME" --headless=new --disable-gpu --no-pdf-header-footer --allow-file-access-from-files \
  --print-to-pdf="$PWD/../Agent-Project-Board-Presentation.pdf" "file://$PWD/slides.html" 2>/dev/null
echo "wrote docs/Agent-Project-Board-Presentation.pdf"
