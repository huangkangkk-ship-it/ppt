#!/usr/bin/env python3
"""Losslessly package selected original Tile00 Sprite v2 layers and ObjectTable actions."""
from __future__ import annotations

import argparse
import base64
import json
import struct
from pathlib import Path

TILES = {
    "grass": "fx/Tile00/Grass00.bin",
    "road": "fx/Tile00/Road00.bin",
    "box": "fx/Tile00/BoxGray.bin",
    "tree": "fx/Tile00/Tree00.bin",
    "house": "fx/Tile00/HouseBlue.bin",
    "fountain": "fx/Tile00/Fountain00.bin",
    "windmill": "fx/Tile00/Windmill.bin",
    "herb": "fx/Tile00/Herb00.bin",
    "grass1": "fx/Tile00/Grass01.bin",
    "road1": "fx/Tile00/Road01.bin",
    "road2": "fx/Tile00/Road02.bin",
    "boxRed": "fx/Tile00/BoxRed.bin",
    "boxOrange": "fx/Tile00/BoxOrange.bin",
    "houseRed": "fx/Tile00/HouseRed.bin",
    "houseYellow": "fx/Tile00/HouseYellow.bin",
}


def u32(data: bytes, pos: int) -> int:
    if pos < 0 or pos + 4 > len(data):
        raise ValueError(f"ObjectTable read out of bounds at 0x{pos:x}")
    return struct.unpack_from("<I", data, pos)[0]


def read_string(data: bytes, pos: int) -> tuple[str, int]:
    size = u32(data, pos)
    pos += 4
    if size > 4096 or pos + size > len(data):
        raise ValueError(f"Invalid ObjectTable string length: {size}")
    return data[pos:pos + size].decode("latin1"), pos + size


def read_leaf_actions(data: bytes, object_name: str) -> dict[str, dict]:
    count = u32(data, 0)
    if count > 200_000:
        raise ValueError("Unreasonable ObjectTable entry count")
    pos = 4
    entries = []
    for _ in range(count):
        name, pos = read_string(data, pos)
        offset = u32(data, pos)
        pos += 4
        entries.append((name, offset))
    offset = next((value for name, value in entries if name == object_name), None)
    if offset is None or offset == 0xFFFFFFFF:
        raise ValueError(f"Missing ObjectTable leaf: {object_name}")
    pos = offset
    action_count = u32(data, pos)
    pos += 4
    if action_count > 4096:
        raise ValueError(f"Unreasonable action count for {object_name}")
    actions = {}
    for _ in range(action_count):
        action, pos = read_string(data, pos)
        resource, pos = read_string(data, pos)
        frame_count = u32(data, pos)
        pos += 4
        if frame_count > 16384 or pos + frame_count * 8 > len(data):
            raise ValueError(f"Invalid frame records: {object_name}/{action}")
        steps = []
        for _ in range(frame_count):
            frame_index, delay_ticks = struct.unpack_from("<Ii", data, pos)
            pos += 8
            steps.append({"frameIndex": frame_index, "delayTicks": delay_ticks})
        actions[action] = {"resource": resource, "steps": steps}
    return actions


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resource", type=Path, default=Path("resource"))
    parser.add_argument("--output", type=Path, default=Path("web/original-map-tiles.js"))
    args = parser.parse_args()

    fx_root = args.resource / "fx"
    manifest = json.loads((fx_root / "_idd_manifest.json").read_text(encoding="utf-8"))
    manifest_entries = {
        entry["file"].replace("\\", "/").casefold(): entry
        for entry in manifest["entries"]
    }
    tiles = {}
    frame_counts = {}
    for key, relative in TILES.items():
        path = args.resource / relative
        raw = path.read_bytes()
        if len(raw) < 16:
            raise ValueError(f"Short Sprite v2 file: {path}")
        frames, version, atlas_count = struct.unpack_from("<3I", raw)
        if version != 2 or not frames or not atlas_count:
            raise ValueError(f"Invalid Sprite v2 header: {path}")
        manifest_key = relative.removeprefix("fx/").casefold()
        meta = manifest_entries.get(manifest_key)
        if not meta:
            raise ValueError(f"Missing manifest entry for {relative}")
        frame_counts[key] = frames
        tiles[key] = {
            "static": base64.b64encode(raw).decode("ascii"),
            "adjust": None,
            "source": relative,
            "sha256": meta["sha256"],
        }

    object_table = (fx_root / "ObjectTable" / "ObjectTable.bin").read_bytes()
    raw_states = {
        "boxBroken": ("Tile00_Box/BoxGray", "Broken", "box"),
        "boxRedBroken": ("Tile00_Box/BoxRed", "Broken", "boxRed"),
        "boxOrangeBroken": ("Tile00_Box/BoxOrange", "Broken", "boxOrange"),
        "fountain": ("Tile00_Static/Fountain00", "Default", "fountain"),
        "windmill": ("Tile00_Static/Windmill", "Default", "windmill"),
        "herb": ("Tile00_Passable/Herb00", "Default", "herb"),
        "herbShakenHorz": ("Tile00_Passable/Herb00", "ShakenHorz", "herb"),
        "herbShakenVert": ("Tile00_Passable/Herb00", "ShakenVert", "herb"),
    }
    states = {}
    for key, (object_name, action_name, sprite_key) in raw_states.items():
        action = read_leaf_actions(object_table, object_name).get(action_name)
        if action is None:
            raise ValueError(f"Missing ObjectTable action {object_name}/{action_name}")
        if not action["steps"] or any(step["frameIndex"] >= frame_counts[sprite_key] for step in action["steps"]):
            raise ValueError(f"Invalid frame reference in {object_name}/{action_name}")
        states[key] = {
            "name": action_name,
            "spriteKey": sprite_key,
            "steps": action["steps"],
        }

    bundle = {
        "schema": "ppt/original-map-tile-bundle@1",
        "source": "krrr/BnbEmuResource",
        "theme": "Tile00",
        "tickMs": 30,
        "tiles": tiles,
        "states": states,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        "/* Lossless original Tile00 Sprite v2 map layers and ObjectTable timings. */\n"
        "window.PPT_ORIGINAL_MAP_TILES = "
        + json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
        + ";\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "tiles": {key: {"bytes": len(base64.b64decode(value["static"])), "sha256": value["sha256"]} for key, value in tiles.items()},
        "states": {key: [step["frameIndex"] for step in value["steps"]] for key, value in states.items()},
        "original_assets_untouched": True,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
