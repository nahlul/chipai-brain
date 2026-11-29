# Delivering and verifying a static artifact

Operational recipes for the last mile: get the files right, verify them for real, hand them over.

## 1. Exact-file delivery

The folder must contain exactly the files that were requested. Nothing extra, nothing missing.

Check it programmatically instead of by eye:

```bash
cd /path/to/artifact
python3 - <<'PY'
from pathlib import Path
root = Path('.')
files = sorted(p.name for p in root.iterdir() if p.is_file())
expected = ['index.html', 'script.js', 'style.css']
assert files == expected, f'unexpected contents: {files}'
print('files:', files)
print('sizes:', {p.name: p.stat().st_size for p in root.iterdir() if p.is_file()})
PY
```

Also assert the HTML actually references the siblings it claims to (`style.css`, `script.js`) and that no removed dependency is still linked:

```bash
python3 - <<'PY'
from pathlib import Path
html = Path('index.html').read_text()
for ref in ('style.css', 'script.js'):
    assert ref in html, f'missing link: {ref}'
for dead in ('leaflet', 'unpkg.com'):
    assert dead not in html.lower(), f'stale dependency still linked: {dead}'
print('links ok')
PY
```

Syntax gate before delivery:

```bash
node --check script.js          # JS
python3 -c "from html.parser import HTMLParser; HTMLParser().feed(open('index.html').read())"   # HTML parse
```

## 2. Building the ZIP without assuming `zip` exists

`zip`, `7z`, and `unzip` are frequently absent on minimal Linux images. Do not let a missing binary block delivery — build the archive with the stdlib, and list it back to prove the contents.

```python
import zipfile
from pathlib import Path

src = Path('artifact-folder')
out = Path('artifact-folder.zip')

with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for name in ('index.html', 'style.css', 'script.js'):   # explicit list, not iterdir()
        z.write(src / name, f'artifact-folder/{name}')

with zipfile.ZipFile(out) as z:
    for i in z.infolist():
        print(i.filename, i.file_size)
print('zip bytes:', out.stat().st_size)
```

Iterate an explicit filename list rather than globbing the directory, so a stray temp file can never end up inside the archive.

On macOS/Linux the same job can use `ditto -c -k` / `tar -a -c` but the stdlib path works everywhere Python does.

## 3. Verification loop that actually proves the page works

Serve over HTTP — `file://` changes CORS, module, and fetch behaviour and hides real problems.

```bash
python3 -m http.server 8899 --bind 127.0.0.1
```

Run it as a background process; never `&` a server inside a foreground command (the shell call blocks or gets rejected). Then probe in a follow-up call.

### Screenshot positioning

If the page uses `scroll-behavior: smooth`, a plain `window.scrollTo(0, y)` in an automated browser blocks on the animation. Use instant behaviour:

```js
window.scrollTo({top: document.querySelector('#section').offsetTop - 70, left: 0, behavior: 'instant'})
```

### Overflow check per viewport

```js
[window.innerWidth, document.body.scrollWidth]   // both must be equal
```

Check at a real desktop width (~1440), a tablet (~780), and a phone (~390 and ~360). `scrollWidth > innerWidth` means a horizontal scrollbar the user will see.

### Assert the removed thing is really gone

After ripping out a dependency, prove it at runtime, not just in the diff:

```js
({
  has_map: Boolean(document.getElementById('map')),
  leaflet_defined: typeof L !== 'undefined',
  sections: Array.from(document.querySelectorAll('main > section')).map(s => s.id),
})
```

Grep the files too — dead CSS selectors survive a markup deletion and quietly bloat the stylesheet:

```bash
grep -nE '\.map-wrap|\.gampong-pin|\.pengaduan|\.form-feedback|\.field-error' style.css
```

Expect nothing. If selectors remain for markup that no longer exists, delete the block in one contiguous slice rather than dozens of micro-edits, then re-run the syntax gate.

### Interaction timing

A tab/modal/panel whose content swaps after a CSS transition cannot be asserted immediately. Wait past the declared delay (a few hundred ms) before reading the new text. A test that reads too early reports a false failure and sends you debugging working code.

### Console truth

Only trust the browser tool's own console output. A custom `window.__consoleErrors` array that you populate yourself proves nothing — if nothing was hooked, it is empty because it was never written to.

## 4. Slicing dead code safely

When removing a whole feature (map, form, module), find stable start/end markers and cut once:

```python
s = path.read_text()
start = s.index('  /* ====== 6. FEATURE')
end = s.index('  /* ====== INITIALISATION')
assert 0 <= start < end
path.write_text(s[:start] + s[end:])
```

Then re-check with the syntax gate and re-grep for the identifiers the deleted code exported — leftover call sites are the usual breakage (`initMap is not defined`). Remove the call site too; a guarded `if (!el) return` that silently no-ops is a worse outcome than a clean deletion because it hides the dead reference.

## 5. Final report content

State, briefly:

- artifact path and folder contents
- what interactive features exist and that each one works locally
- what the artifact explicitly does **not** do (no submission endpoint, no live data, illustrative names)
- verification performed (viewports checked, interactions exercised, console status)

The "does not do" line is not a disclaimer to bury — it is the difference between an artifact the user can hand in and one that misrepresents their project.
