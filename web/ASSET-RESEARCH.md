# Original PopTag asset-format research

This repository consumes the original assets through the read-only Git submodule at `resource`.
The source files are not edited, re-encoded, renamed, or copied into the web runtime.

## Confirmed from the upstream manifests

| Resource group | Manifest entries |
| --- | ---: |
| `CharTE` | 19,206 |
| `EmoTE` | 9,825 |
| `fx` | 8,011 |

The resource repository contains individual binary resource files and manifest metadata; it does not contain a single ZIP/7z archive that needs to be extracted.

## Confirmed binary observations

- Several character/effect files such as `CharDeco_A0015Down.bin`, `Bubble00.bin`, and `C00-EmotionA001LayerStatic.bin` are structured binary data, not browser-ready PNG/JPEG files.
- The sample `CharTE/IDDX/IconA06_10_0001icon.bin` begins with `PACK0001`. Its container consists of repeated little-endian `compressed_size`, `raw_size`, and zlib payload blocks. The sampled file has two valid blocks (51 → 52 bytes and 772 → 1,412 bytes).
- The original manifest SHA-256 values are used to check that sampled files remain byte-for-byte unchanged.

These findings establish how to inspect the resource container, but **do not yet establish the pixel format or animation-frame layout**. The binary payload must not be guessed into a texture format.

## Current web-game status

`web/index.html` is still the first playable Canvas gameplay prototype. Its simple drawn player shapes are placeholders, not original PopTag character models. It must not be described as a faithful original-art port yet.

## Next technical milestones

1. Reverse the character/effect frame headers and their references in the object tables.
2. Identify the pixel encoding, alpha/palette handling, frame dimensions, pivots, and timing.
3. Build a read-only browser decoder and verify a single original character animation against the Windows client.
4. Replace the placeholder player, bomb, flame, and tile drawings only after those exact original assets render correctly.
5. Preserve source bytes; all browser decoding happens in memory.

## Reproducible probe

With the submodule checked out:

```sh
python3 tools/probe_original_assets.py --resource resource --output build/original-assets/asset-probe.json
```

The script is read-only. The `web-game-check` GitHub Actions workflow runs it and uploads only the format/integrity report, not a second copy of the original art.
