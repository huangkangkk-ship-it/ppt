# Original PopTag asset-format research

This repository consumes the original assets through the read-only Git submodule at `resource`.
The upstream source files are never edited. Selected original binary files are copied byte-for-byte into browser bundles; decoding and compositing happen in memory.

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

This was the initial format probe. Later Sprite v2 analysis established the frame-table and RLE pixel encodings for the selected `fx` character, bomb, and Tile00 map assets; unrelated PACK0001 icon payloads remain a separate, not-yet-decoded format.

## Current web-game status (updated)

The playable Canvas prototype now uses selected original assets rather than only procedural placeholders:

- Four distinct original characters C00-C03, with original Blink, Die, Faint, Hurrah, and four directional Walk actions and their ObjectTable frame/timing records.
- Original Bubble00 bomb and explosion animation.
- Original pickup sprites for `fx/Item/Fire.bin`, `Roller.bin`, and `Bomb.bin`, with upstream SHA-256 values checked by the Node validation script.
- Original Tile00 Grass00/Grass01, Road00/Road01/Road02, BoxGray/BoxRed/BoxOrange, Tree00, HouseRed/Blue/Yellow, Fountain00, Windmill, and Herb00 map graphics, with crate break and scenery animation timings sourced from ObjectTable.
- Original `fx/Item/Fire.bin`, `Roller.bin`, and `Bomb.bin` pickup sprites for firepower, speed, and extra-bomb drops; each embedded byte stream is checked against the upstream manifest SHA-256.
- Original Village00 map layout is decoded from `fx/Map/Village00.bin`: 15×13 cells, four original spawn points, 93 walls, 70 boxes, and 32 open cells. The source map bytes and SHA-256 are embedded in `original-map-layout.js`; tile IDs are resolved through the original ObjectTable and TileInfoList. Its item table is preserved: spawn probability 100, six weight overrides, and no fixed item placements. All 143 ItemAttr definitions and the source bytes are bundled; the original 32,768-entry weighted pool and MSVC LCG precomputation now assign hidden items to boxes. The HTML game currently renders Bomb, Fire, and Roller; other weighted item effects remain unimplemented.
- Original source bytes are embedded losslessly in `original-sprites.js`, `original-characters.js`, `original-map-tiles.js`, `original-map-layout.js`, and `original-items.js`. Gameplay rendering uses the identity palette so the original source pixels are not recolored.

This is still a focused original-art port, not a complete PopTag recreation. Village00 is the first integrated original level; the other map templates in `fx/Map` have not yet been connected. Other character/effect assets, additional item art, audio, menus, online services, and the original client rules remain incomplete.

## Next technical milestones

1. Add more original `fx/Map/*.bin` level layouts and a map selector, reusing the ObjectTable/TileInfoList resolver.
2. Expand original effect and power-up coverage, including crate drop and item animations.
3. Verify more animation states and collision/pivot alignment against the original Windows client.
4. Test the complete build on Android and the Hisense projector browser for touch controls, frame rate, offline launch, and display scaling.
5. Continue preserving source bytes; all browser decoding happens in memory.

## Original level/map resource discovery (experimental)

A separate read-only helper, `tools/inventory_original_level_resources.py`, was added to identify likely level/map files in the resource submodule. It records candidate paths, sizes, SHA-256 hashes, the first 64 bytes, and printable strings for format triage. It does not modify source assets and is intentionally not part of required CI yet: the first workflow integration did not complete successfully, and the inventory output must be validated before it can become a required build step.

Run it manually from the repository root:

```sh
python3 tools/inventory_original_level_resources.py --resource resource --output build/original-assets/level-resource-inventory.json
```

The next step is to inspect the resulting candidate list and identify the actual level-layout container before writing a parser. No procedural map is being presented as an original level.

## Reproducible probe

With the submodule checked out:

```sh
python3 tools/probe_original_assets.py --resource resource --output build/original-assets/asset-probe.json
```

The script is read-only. The `web-game-check` GitHub Actions workflow runs it and uploads only the format/integrity report, not a second copy of the original art.

## ObjectTable animation reference indexing

The three original ObjectTable files have a common structure, confirmed by the upstream
`tools/data/convert_cn_maps.py` parser:

- a little-endian object count;
- repeated object name + data offset entries;
- `0xFFFFFFFF` offset marks a category node;
- each non-category object contains actions;
- each action contains an action name, resource name, frame count, and exactly
  `frame_count * 8` bytes of frame records.

The new `tools/index_original_sprite_tables.py` reads all three tables
(`CharTE/ObjectTable/CharTEObjectTable.bin`,
`EmoTE/ObjectTable/EmoTEObjectTable.bin`,
`fx/ObjectTable/ObjectTable.bin`) and exports the action/resource/frame links.
The 8-byte frame records are preserved as hex, not assigned guessed meanings.
GitHub Actions uploads this index as `PPT-Original-Animation-Index`.

This is a meaningful step toward the original animation pipeline, but it is not
yet a decoded sprite renderer. The remaining work is to map frame records to
resource frame payloads, decode the pixel format and offsets, and verify timing
and layering against the original client before using them in the HTML game.

### CI result: original animation index

The first complete read of the three original ObjectTables succeeded:

| Table | Objects | Actions | Frame records | Unique resource refs |
| --- | ---: | ---: | ---: | ---: |
| CharTE | 11,702 | 17,888 | 82,151 | 13,769 |
| EmoTE | 8,965 | 11,075 | 80,600 | 8,961 |
| fx | 2,960 | 10,107 | 53,761 | 3,844 |

The index parser validated each table through its final byte and retained every frame record as
an 8-byte raw hex string. The CI job passed. This confirms that the original resources have a
substantial explicit action-to-resource-to-frame reference layer. It does **not** yet decode
those frame records into image rectangles, pivots, pixel data, or timing.

### Verified action-to-layer linkage (CI PASS)

The index now resolves ObjectTable resource names to the matching original
`LayerStatic` and `LayerAdjust` files. The A/B marker is retained as part
of the resource name (for example, `Character/C00-WalkDown_A` maps to
`C00-WalkDown_ALayerStatic.bin` and `C00-WalkDown_ALayerAdjust.bin`).

| Table | Objects | Actions | Frame records | Actions linked to layer files |
| --- | ---: | ---: | ---: | ---: |
| CharTE | 11,702 | 17,888 | 82,151 | 5,186 |
| EmoTE | 8,965 | 11,075 | 80,600 | 617 |
| fx | 2,960 | 10,107 | 53,761 | 4,123 |

Concrete check: `fx/ObjectTable` object `Character/C00_A` maps its
`Walk Down` action to `Character/C00-WalkDown_A`, with 6 frame records,
and the exact original `C00-WalkDown_ALayerStatic.bin` /
`C00-WalkDown_ALayerAdjust.bin` files. The same mapping is confirmed for
left, up, right, and blink actions. This is now machine-checked in CI.

This initial indexing step was later supplemented by the Sprite v2 decoder and browser renderer. For the selected `fx` character actions, frame records are now interpreted as `frameIndex:u32` plus `delayTicks:i32`, and the corresponding Sprite v2 frames are checked against those indices. The original 8-byte records remain preserved in the index for independent verification.


## Raw animation frame-record probe

A second read-only tool, `tools/probe_original_frame_records.py`, now extracts a concrete sample action from each of CharTE, EmoTE, and fx. It writes each 8-byte frame record as:

- the exact original 8-byte hex string;
- the first little-endian DWORD as an unsigned integer;
- the second little-endian DWORD as an unsigned integer.

It also reads the linked `LayerStatic` and `LayerAdjust` files, reports their first 64 bytes and first 16 little-endian DWORDs, and verifies their SHA-256 against the original manifest. The DWORDs are deliberately unnamed: interpreting them as frame index, duration, rectangle, pivot, or flags without matching client code would be speculation. The CI workflow runs this probe and uploads `PPT-Original-Frame-Record-Probe`.

This step narrows the reverse-engineering target to concrete, integrity-checked action/frame/layer examples. The selected Sprite v2 pixels are now decoded and rendered by the browser decoder described below.

## Layer pair and icon payload probe

The read-only structural probe now compares actual linked `LayerStatic` / `LayerAdjust` pairs and expands the two zlib blocks in `CharTE/IDDX/IconA06_10_0001icon.bin` without modifying the source files.

Observed sample sizes and common-prefix lengths:

| Resource group | LayerStatic | LayerAdjust | Common prefix |
|---|---:|---:|---:|
| CharTE | 30,458 bytes | 10,027 bytes | 2,480 bytes |
| EmoTE | 50,131 bytes | 63,778 bytes | 72 bytes |
| fx | 6,995 bytes | 11,941 bytes | 16 bytes |

The first three little-endian DWORDs are respectively `(44, 2, 44)`, `(32, 2, 6)`, and `(10, 2, 10)` for these selected samples. These are observations only; their field meanings are not yet established. The static/adjust files are not interchangeable: their lengths and divergence points differ substantially.

The selected IDDX icon file contains two zlib blocks whose expanded sizes are 52 and 1,412 bytes. The expanded prefixes are binary structures, not PNG, BMP, DDS, GIF, or RIFF file headers. Thus PACK0001 decompression is only the outer container step; the inner icon/image representation still needs decoding.

The CI artifact `PPT-Original-Layer-Layout-Probe` preserves the full sample headers, common-prefix/difference offsets, and decompressed block prefixes for continued analysis. No source resource bytes are changed.

## Sprite v2 decoding and C00 character animation

A strict read-only parser now confirms that the sampled `LayerStatic` and `LayerAdjust` files use the Sprite v2 container:
- 16-byte little-endian header: frame count, version (`2`), atlas count, reserved field.
- Atlas directory: one little-endian height/width pair per atlas.
- 48-byte frame descriptors, including hot-spot coordinates, atlas index, crop rectangle, and additional raw fields.
- Length-prefixed atlas payloads, with scanline RLE. The tested samples include BGR24 (`0xC0`) and RGB565 encodings; the decoder also supports the split-alpha `0xC1` variant.

The exact original `fx/Character/C00-WalkDown_A` pair validates as 5 frames in both layers, with 5 atlases each. The browser decoder in `web/sprite-v2.js` reconstructs RGBA pixels, crops frames, aligns the two layers by their hot spots, composites them, and can apply the original nine-color HLS palette to the adjust layer. For this build, the gameplay renderer uses the identity palette for both teams so the embedded source pixels are not recolored. `web/original-sprites.js` embeds the selected original C00 layer bytes losslessly as base64; it also includes ObjectTable animation states and timing.

The C00 ObjectTable contains 76 states. Its Walk Down state references `Character/C00-WalkDown_A` and uses the sequence `0,1,2,0,3,4`, each for 3 ticks. The tick duration is 30 ms, so each step lasts 90 ms. The game uses these source step indices and tick values rather than inventing a new animation cadence.

The standalone HTML game draws four distinct original character models: C00, C01, C02, and C03. C00 remains in `original-sprites.js`; the additional C01-C03 bundles are in `original-characters.js`. Each additional character includes the original Blink, Die, Faint, Hurrah, and four directional Walk actions, with its original ObjectTable frame indices and tick timings. The layer bytes are copied losslessly as base64; C02's single-layer actions remain single-layer rather than being given fabricated adjust data. The four battle players are assigned C00-C03 respectively, with the original geometric placeholder retained only as a fallback if decoding fails. This remains a focused playable character subset, not the full resource collection.

### Original C00 idle blink is now played in-game

The HTML renderer now schedules the original C00 `blink` ObjectTable action while a character is standing still. It uses the original action's seven frame/timing records and the separately decoded original `blink` Sprite v2 layer pair; movement interrupts the idle action and returns to the direction-specific walk cycle. The browser code does not alter the embedded source bytes. CI checks that every blink frame index is within the original blink sprite's frame table and runs the JavaScript syntax/offline package checks.

The same idle blink scheduling is used for C01-C03 from each character's own ObjectTable state. The arena embeds original Tile00 Sprite v2 resources for Grass00, Road00, BoxGray, Tree00, HouseBlue, Fountain00, Windmill, and Herb00. The BoxGray Broken, Fountain00 Default, Windmill Default, and Herb00 actions use the original ObjectTable frame/timing records. Bubble00 supplies the original bomb and explosion animation. The board layout is still procedurally generated rather than reconstructed from original per-level map data; additional power-up art beyond Fire/Roller/Bomb, other map themes, audio, menus, and the full game client remain outside this integration.
