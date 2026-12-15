#!/usr/bin/env bash
# Terapkan ulang tema minimalis 9router setelah `npm i -g 9router` (upgrade menimpa build).
# Pakai: sudo bash apply.sh
set -euo pipefail
APP=/usr/lib/node_modules/9router/app
CSS_DIR="$APP/.next-cli-build/static/css"
SRC="$(cd "$(dirname "$0")" && pwd)/chip-simple-theme.css"

# 1. stylesheet tambahan di public (URL baru -> tidak kena cache Cloudflare lama)
cp "$SRC" "$APP/public/chip-simple.css"

# 2. suntik <link> ke semua HTML hasil prerender
python3 - "$APP" <<'PY'
import pathlib,sys
app=pathlib.Path(sys.argv[1])
link='<link rel="stylesheet" href="/chip-simple.css?v=2"/>'
n=0
for f in (app/'.next-cli-build/server').rglob('*.html'):
    s=f.read_text(errors='ignore')
    if 'chip-simple.css' in s or '</head>' not in s: continue
    f.write_text(s.replace('</head>', link+'</head>',1)); n+=1
print('html disuntik:',n)
PY

# 3. tempel juga ke bundle tailwind (jaga-jaga kalau HTML cache diregenerasi)
MAIN="$CSS_DIR/d35b736e3574e1b2.css"
cp "$MAIN" "$MAIN.orig" 2>/dev/null || true
grep -q "chip-simple-theme" "$MAIN" || cat "$SRC" >> "$MAIN"

systemctl restart 9router
sleep 5
systemctl is-active 9router
