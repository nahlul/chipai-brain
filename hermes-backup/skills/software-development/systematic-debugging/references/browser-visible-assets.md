# Browser-Visible Asset Debugging

Use this recipe for broken images, downloads, media previews, or uploaded files that cross a browser, API, database, and storage layer.

## Boundary checklist

| Boundary | Verify | Common failure |
|---|---|---|
| Browser → API | The exact requested URL, status, and response headers | Frontend renders a persisted loopback URL such as `localhost` |
| Upload API → database | The URL/path written after upload | The API response looks correct but the database keeps an old or wrong value |
| Database → storage | The persisted path maps to an existing object | Storage and database use different prefixes or folders |
| Storage → HTTP response | Response bytes and `Content-Type` | A resize/re-encode keeps `.png` while the bytes are JPEG |
| Public origin → browser | The asset loads from the user-facing host | Internal host/port works only on the server itself |

## Minimal probes

```bash
# Request the asset with a real GET; HEAD may be unsupported by a route.
curl -sS -D /tmp/asset.headers PUBLIC_ASSET_URL -o /tmp/asset.bin
cat /tmp/asset.headers
file /tmp/asset.bin

# Compare a downloaded object with the local storage object when available.
sha256sum /tmp/asset.bin /path/to/storage/object
```

Use a real database client to inspect the persisted `image_url` or storage path. For an image rendered in a browser, assert all of the following:

- the final `img.src` is reachable from the public origin;
- `img.complete` is true;
- `img.naturalWidth > 0`;
- the page has no broken-image requests.

When a probe needs database operators or shell metacharacters (`$set`, `$regex`, `$replaceOne`), write the probe to a `.py` file and run that file. Inline `python -c` / heredoc one-liners lose `$` tokens to shell expansion and fail with misleading errors such as `update only works with $ operators`.

## Repair rules

- Persist a configured public origin or a relative asset URL; never persist `localhost`/`127.0.0.1` for assets meant for other devices.
- If legacy records contain a bad origin, migrate those records as part of the fix; changing only the upload code leaves existing content broken.
- If the server transforms uploads, detect the output format from the output bytes and return that MIME type. Filename extensions are not authoritative after transformation.
- Retest the exact public URL after the service restart, then run the browser check; a successful upload response alone does not prove the asset is usable.