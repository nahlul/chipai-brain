#!/usr/bin/env bash
# Re-apply tema datar (flat, ala desktop Linux) ke 9router setelah upgrade npm.
# Pakai: sudo bash apply.sh
set -euo pipefail
APP=/usr/lib/node_modules/9router/app
SRC="$(cd "$(dirname "$0")" && pwd)/chip-simple-theme.css"
V=$(date +%s | tail -c 5)

cp "$SRC" "$APP/public/chip-simple.css"

python3 - "$APP" "$V" <<'PY'
import pathlib,re,sys
app=pathlib.Path(sys.argv[1]); v=sys.argv[2]
link=f'<link rel="stylesheet" href="/chip-simple.css?b={v}"/>'
n=0
for f in (app/'.next-cli-build/server').rglob('*.html'):
    s=f.read_text(errors='ignore')
    if '</head>' not in s: continue
    s2=re.sub(r'<link rel="stylesheet" href="/chip-simple\.css[^"]*"/>','',s)
    s2=s2.replace('</head>', link+'</head>',1)
    if s2!=s: f.write_text(s2); n+=1
print('html disuntik:',n)
PY

systemctl restart 9router
sleep 5
systemctl is-active 9router
curl -s -o /dev/null -w "login via tunnel: %{http_code}\n" https://9router.chiphoster.com/login || true
