#!/usr/bin/env python3
"""Decode the original Village00 map template without changing source resources."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import struct
from pathlib import Path

TILE_KEYS = {
    "Tile00_Ground/Grass00": "grass",
    "Tile00_Ground/Grass01": "grass1",
    "Tile00_Ground/Road00": "road",
    "Tile00_Ground/Road01": "road1",
    "Tile00_Ground/Road02": "road2",
    "Tile00_Static/Tree00": "tree",
    "Tile00_Static/HouseBlue": "house",
    "Tile00_Static/HouseRed": "houseRed",
    "Tile00_Static/HouseYellow": "houseYellow",
    "Tile00_Static/Fountain00": "fountain",
    "Tile00_Box/BoxRed": "boxRed",
    "Tile00_Box/BoxOrange": "boxOrange",
}


def u32(data: bytes, pos: int) -> int:
    return struct.unpack_from("<I", data, pos)[0]


def i32(data: bytes, pos: int) -> int:
    return struct.unpack_from("<i", data, pos)[0]


def read_object_names(raw: bytes) -> list[str]:
    count = u32(raw, 0)
    if count > 200_000:
        raise ValueError("Unreasonable ObjectTable entry count")
    pos = 4
    names = []
    for _ in range(count):
        size = u32(raw, pos)
        pos += 4
        if size > 4096 or pos + size + 4 > len(raw):
            raise ValueError("Invalid ObjectTable name record")
        names.append(raw[pos:pos + size].decode("latin1"))
        pos += size + 4  # name bytes plus object offset
    return names


def read_tile_info(raw: bytes) -> dict[str, dict]:
    xml_size = u32(raw, 0)
    if xml_size > len(raw) - 4:
        raise ValueError("TileInfoList XML length exceeds file")
    xml = raw[4:4 + xml_size].decode("utf-8")
    result = {}
    pattern = re.compile(r'<Tile\s+Name="([^"]+)"\s+Data="([0-9a-fA-F]{104})"\s*/?>')
    for name, encoded in pattern.findall(xml):
        values = struct.unpack("<13i", bytes.fromhex(encoded))
        kind, f1, f2 = values[:3]
        f10 = values[10]
        result[name] = {
            "type": kind,
            "f1": f1,
            "f2": f2,
            "isPinTile": kind == 0 and ((f10 >> 16) & 0xFFFF) >= 10000,
        }
    return result


def decode_map(raw: bytes, object_names: list[str], tile_info: dict[str, dict], require_sprite_mapping: bool = True, include_object_names: bool = False) -> dict:
    if len(raw) < 72:
        raise ValueError("Map template is shorter than its fixed header")
    header = struct.unpack_from("<18i", raw, 0)
    (
        version, max_team, old_format, width, height, max_player,
        level_limit, premium_only, ghost_start, ghost_frequency,
        arg_68, airplane_first_drop, airplane_interval, mission_type,
        lap_tile_count, lap_time, lap_bonus, sync_game_object_count,
    ) = header
    if version != 1000 or width <= 0 or height <= 0 or width * height > 4096:
        raise ValueError(f"Unsupported map header: version={version}, size={width}x{height}")
    if not (1 <= max_player <= 16):
        raise ValueError(f"Invalid maxPlayer: {max_player}")

    pos = 72
    extra_flag = i32(raw, pos)
    pos += 4
    spawns = []
    for _ in range(max_player):
        if pos + 8 > len(raw):
            raise ValueError("Truncated spawn point table")
        col, row = struct.unpack_from("<ii", raw, pos)
        pos += 8
        if not (0 <= col < width and 0 <= row < height):
            raise ValueError(f"Spawn outside map: ({col}, {row})")
        spawns.append({"col": col, "row": row})

    link_count = u32(raw, pos)
    pos += 4
    if link_count > 4096 or pos + link_count * 16 > len(raw):
        raise ValueError("Invalid map link table")
    links_raw = raw[pos:pos + link_count * 16]
    pos += link_count * 16

    cells = []
    counts: dict[str, int] = {}
    for row in range(height):
        for col in range(width):
            if pos + 8 > len(raw):
                raise ValueError("Truncated map cell table")
            ground_id, block_id = struct.unpack_from("<ii", raw, pos)
            pos += 8

            ground_name = object_names[ground_id] if 0 <= ground_id < len(object_names) else None
            block_name = object_names[block_id] if 0 <= block_id < len(object_names) else None
            ground_key = TILE_KEYS.get(ground_name) if ground_name else None
            block_key = TILE_KEYS.get(block_name) if block_name else None
            if require_sprite_mapping and ground_name and not ground_key:
                raise ValueError(f"No embedded ground sprite mapping for {ground_name}")
            if require_sprite_mapping and block_name and not block_key:
                raise ValueError(f"No embedded block sprite mapping for {block_name}")

            ground_spec = tile_info.get(ground_name, {}) if ground_name else {}
            block_spec = tile_info.get(block_name, {}) if block_name else {}
            kind = "EMPTY"
            durability = 0
            width_cells = height_cells = 1
            movable = False
            if block_id >= 0:
                tile_type = block_spec.get("type", 1)
                f1, f2 = block_spec.get("f1", 1), block_spec.get("f2", 1)
                if tile_type == 1:
                    kind = "WALL"
                    width_cells = max(1, min(16, f1))
                    height_cells = max(1, min(16, f2))
                elif tile_type == 2:
                    movable = f2 != 0
                    kind = "MOVABLE_BOX" if movable else "BOX"
                    durability = max(1, f1)
                elif tile_type == 3:
                    kind = "BARBED_WIRE" if f1 == 0 else "PASSABLE"
                else:
                    kind = "WALL"
            counts[kind] = counts.get(kind, 0) + 1
            cell = {
                "row": row,
                "col": col,
                "groundKey": ground_key,
                "blockKey": block_key,
                "groundObjectId": ground_id,
                "blockObjectId": block_id,
                "kind": kind,
                "durability": durability,
                "widthCells": width_cells,
                "heightCells": height_cells,
                "isMovable": movable,
                "isPinTile": bool(ground_spec.get("isPinTile", False)),
            }
            if include_object_names:
                cell["groundObjectName"] = ground_name
                cell["blockObjectName"] = block_name
            cells.append(cell)

    for spawn in spawns:
        cell = cells[spawn["row"] * width + spawn["col"]]
        if cell["kind"] != "EMPTY":
            raise ValueError(f"Spawn point is blocked: {spawn}")

    def read_c_string() -> str:
        nonlocal pos
        size = i32(raw, pos)
        pos += 4
        if size <= 0 or size >= 256 or pos + size > len(raw):
            raise ValueError(f"Invalid map item name length: {size}")
        value = raw[pos:pos + size].decode("latin1").split(chr(0), 1)[0]
        pos += size
        return value

    override_count = i32(raw, pos)
    pos += 4
    if override_count < 0 or override_count > 1000:
        raise ValueError(f"Invalid item override count: {override_count}")
    weight_overrides = []
    for _ in range(override_count):
        item_name = read_c_string()
        count = i32(raw, pos)
        pos += 4
        weight_overrides.append({"itemName": item_name, "count": count})
    item_spawn_prob = i32(raw, pos)
    pos += 4
    fixed_count = i32(raw, pos)
    pos += 4
    if fixed_count < 0 or fixed_count > 1000:
        raise ValueError(f"Invalid fixed item count: {fixed_count}")
    fixed_items = []
    for _ in range(fixed_count):
        item_name = read_c_string()
        if pos + 3 > len(raw):
            raise ValueError("Truncated fixed item record")
        col, row, probability = raw[pos], raw[pos + 1], raw[pos + 2]
        pos += 3
        fixed_items.append({"itemName": item_name, "col": col, "row": row, "probability": probability})

    return {
        "version": version,
        "maxTeam": max_team,
        "width": width,
        "height": height,
        "maxPlayer": max_player,
        "levelLimit": level_limit,
        "premiumOnly": premium_only,
        "extraFlag": extra_flag,
        "spawns": spawns,
        "linkCount": link_count,
        "linkData": base64.b64encode(links_raw).decode("ascii"),
        "cells": cells,
        "cellKindCounts": counts,
        "itemTable": {
            "itemSpawnProb": item_spawn_prob,
            "weightOverrides": weight_overrides,
            "fixedItems": fixed_items,
        },
        "tailData": base64.b64encode(raw[pos:]).decode("ascii"),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resource", type=Path, default=Path("resource"))
    parser.add_argument("--map-name", default="Village00")
    parser.add_argument("--output", type=Path, default=Path("web/original-map-layout.js"))
    args = parser.parse_args()

    fx = args.resource / "fx"
    map_path = fx / "Map" / f"{args.map_name}.bin"
    object_path = fx / "ObjectTable" / "ObjectTable.bin"
    tile_info_path = fx / "TileInfo" / "TileInfoList.bin"
    manifest = json.loads((fx / "_idd_manifest.json").read_text(encoding="utf-8"))
    by_path = {entry["file"].casefold(): entry for entry in manifest["entries"]}

    map_raw = map_path.read_bytes()
    object_raw = object_path.read_bytes()
    tile_info_raw = tile_info_path.read_bytes()
    object_names = read_object_names(object_raw)
    tile_info = read_tile_info(tile_info_raw)
    decoded = decode_map(map_raw, object_names, tile_info)

    map_rel = f"Map/{args.map_name}.bin"
    object_rel = "ObjectTable/ObjectTable.bin"
    tile_info_rel = "TileInfo/TileInfoList.bin"
    map_meta = by_path[map_rel.casefold()]
    object_meta = by_path[object_rel.casefold()]
    tile_info_meta = by_path[tile_info_rel.casefold()]

    bundle = {
        "schema": "ppt/original-map-layout@1",
        "source": "krrr/BnbEmuResource",
        "mapName": args.map_name,
        "theme": "Tile00",
        **decoded,
        "sourceData": base64.b64encode(map_raw).decode("ascii"),
        "sourceSha256": map_meta["sha256"],
        "objectTableSha256": object_meta["sha256"],
        "tileInfoSha256": tile_info_meta["sha256"],
        "original_assets_untouched": True,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        "/* Original map cells and spawn points decoded from the source map binary. */\n"
        "window.PPT_ORIGINAL_MAP_LAYOUT = "
        + json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
        + ";\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "map": args.map_name,
        "dimensions": [bundle["width"], bundle["height"]],
        "spawns": bundle["spawns"],
        "cell_kind_counts": bundle["cellKindCounts"],
        "source_sha256": bundle["sourceSha256"],
        "original_assets_untouched": True,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
