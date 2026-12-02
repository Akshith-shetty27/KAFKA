#!/usr/bin/env bash
# Render og-card.html to public/og-image.jpg (1200 × 630) — the image link previews show.
# Needs Google Chrome (headless) and macOS `sips`. Run from anywhere: frontend/og/render-og-image.sh
set -o errexit
here="$(cd "$(dirname "$0")" && pwd)"
chrome="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
png="$(mktemp -t kafka-og).png"

"$chrome" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
  --window-size=1200,630 --virtual-time-budget=6000 \
  --screenshot="$png" "file://$here/og-card.html" >/dev/null 2>&1

sips -s format jpeg -s formatOptions 88 "$png" --out "$here/../public/og-image.jpg" >/dev/null
rm -f "$png"
sips -g pixelWidth -g pixelHeight "$here/../public/og-image.jpg" | tail -2
ls -lh "$here/../public/og-image.jpg" | awk '{print "size:", $5}'
