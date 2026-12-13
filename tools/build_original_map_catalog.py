#!/usr/bin/env python3
"""Index every original map template without changing source resources or artwork."""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
from build_original_map_layout import read_object_names, read_tile_info, decode_map

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resource", type=Path, default=Path("resource"))
    parser.add_argument("--output", type=Path, default=Path("web/original-map-catalog.js"))
    args = parser.parse_args()
    fx = args.resource / "fx"
    map_dir = fx / "Map"
    object_raw = (fx / "ObjectTable" / "ObjectTable.bin").read_bytes()
    tile_raw = (fx / "TileInfo" / "TileInfoList.bin").read_bytes()
    object_names = read_object_names(object_raw)
    tile_info = read_tile_info(tile_raw)
    manifest = json.loads((fx / "_idd_manifest.json").read_text(encoding="utf-8"))
    entries = {e["file"].replace("\\", "/").casefold(): e for e in manifest["entries"]}
    maps = []
    failures = []
    for path in sorted(map_dir.glob("*.bin"), key=lambda p: p.stem.casefold()):
        raw = path.read_bytes()
        rel = f"Map/{path.name}"
        meta = entries.get(rel.casefold())
        if meta is None:
            failures.append({"map": path.stem, "error": "missing manifest entry"})
            continue
        digest = hashlib.sha256(raw).hexdigest()
        if digest != meta["sha256"]:
            failures.append({"map": path.stem, "error": "SHA-256 mismatch"})
            continue
        try:
            decoded = decode_map(raw, object_names, tile_info, require_sprite_mapping=False, include_object_names=True)
            maps.append({
                "name": path.stem,
                "theme": path.stem[:path.stem.find("00")+2] if "00" in path.stem else path.stem.rstrip("0123456789"),
                "width": decoded["width"], "height": decoded["height"],
                "maxPlayer": decoded["maxPlayer"], "maxTeam": decoded["maxTeam"],
                "spawns": decoded["spawns"], "cellKindCounts": decoded["cellKindCounts"],
                "cells": [[c["groundObjectId"], c["blockObjectId"], c["kind"], c["durability"], c["widthCells"], c["heightCells"], c["isMovable"], c["isPinTile"]] for c in decoded["cells"]],
                "itemTable": decoded["itemTable"], "sourceSha256": digest,
            })
        except Exception as exc:
            failures.append({"map": path.stem, "error": str(exc)})
    if not maps:
        raise RuntimeError("No original map templates were decoded")
    dimension_counts = {}
    theme_counts = {}
    player_counts = {}
    for item in maps:
        key = str(item["width"]) + "x" + str(item["height"])
        dimension_counts[key] = dimension_counts.get(key, 0) + 1
        theme_counts[item["theme"]] = theme_counts.get(item["theme"], 0) + 1
        player_key = str(item["maxPlayer"])
        player_counts[player_key] = player_counts.get(player_key, 0) + 1
    bundle = {
        "schema": "ppt/original-map-catalog@1",
        "source": "krrr/BnbEmuResource",
        "mapCount": len(maps), "failureCount": len(failures),
        "objectTableSha256": hashlib.sha256(object_raw).hexdigest(),
        "tileInfoSha256": hashlib.sha256(tile_raw).hexdigest(),
        "objectNames": object_names, "maps": maps, "failures": failures,
        "original_assets_untouched": True,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("/* All decoded original map templates; source artwork is not altered. */\nwindow.PPT_ORIGINAL_MAP_CATALOG = " + json.dumps(bundle, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(json.dumps({"map_count": len(maps), "failure_count": len(failures), "dimensions": dimension_counts, "themes": theme_counts, "max_players": player_counts, "failures": failures[:20], "original_assets_untouched": True}, ensure_ascii=False, indent=2))
    if failures:
        raise SystemExit(2)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
