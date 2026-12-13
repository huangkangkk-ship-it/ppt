#!/usr/bin/env python3
"""Losslessly package selected original Tile00 Sprite v2 layers and timings."""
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
}

ACTIONS = {
    "boxBroken": ("Tile00_Box/BoxGray", "Broken", "box"),
    "fountain": ("Tile00_Static/Fountain00", "Default", "fountain"),
    "windmill": ("Tile00_Static/Windmill", "Default", "windmill"),
    "herb": ("Tile00_Passable/Herb00", "Default", "herb"),
    "herbShakeH": ("Tile00_Passable/Herb00", "ShakenHorz", "herb"),
    "herbShakeV": ("Tile00_Passable/Herb00", "ShakenVert", "herb"),
}


def u32(data: bytes, pos: int) -> int:
    if pos < 0 or pos + 4 > len(data):
        raise ValueError(f"ObjectTable read out of bounds at 0x{pos:x}")
    return struct.unpack_from("<I", data, pos)[0]


def read_string(data: bytes, pos: int) -> tuple[str, int]:
    size = u32(data, pos)
    pos += 4
    if size > 4096 or pos + size > len(data):
        raise ValueError(f"Invalid ObjectTable string length {size}")
    return data[pos:pos + size].decode("latin1"), pos + size


def read_action(data: bytes, object_name: str, action_name: str, sprite_key: str) -> dict:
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
    offset = next((off for name, off in entries if name == object_name), None)
    if offset is None or offset == 0xFFFFFFFF:
        raise ValueError(f"Missing ObjectTable leaf {object_name}")
    pos = offset
    action_count = u32(data, pos)
    pos += 4
    if action_count > 100_000:
        raise ValueError(f"Unreasonable action count in {object_name}")
    for _ in range(action_count):
        name, pos = read_string(data, pos)
        _resource, pos = read_string(data, pos)
        frame_count = u32(data, pos)
        pos += 4
        if frame_count > 100_000 or pos + frame_count * 8 > len(data):
            raise ValueError(f"Invalid frame records in {object_name}/{name}")
        steps = []
        for _ in range(frame_count):
            frame_index, delay_ticks = struct.unpack_from("<Ii", data, pos)
            pos += 8
            steps.append({"frameIndex": frame_index, "delayTicks": delay_ticks})
        if name.casefold() == action_name.casefold():
            return {"name": name, "spriteKey": sprite_key, "steps": steps}
    raise ValueError(f"Missing ObjectTable action {object_name}/{action_name}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resource", type=Path, default=Path("resource"))
    parser.add_argument("--output", type=Path, default=Path("web/original-map-tiles.js"))
    args = parser.parse_args()

    root = args.resource.resolve()
    fx_root = root / "fx"
    table = (fx_root / "ObjectTable" / "ObjectTable.bin").read_bytes()
    tiles = {}
    frame_counts = {}
    for key, relative in TILES.items():
        path = root / relative
        raw = path.read_bytes()
        if len(raw) < 16:
            raise ValueError(f"Short Sprite v2 file: {path}")
        frames, version, atlas_count = struct.unpack_from("<3I", raw)
        if version != 2 or not frames or not atlas_count:
            raise ValueError(f"Invalid Sprite v2 header: {path}")
        tiles[key] = {
            "static": base64.b64encode(raw).decode("ascii"),
            "adjust": None,
            "source": relative,
        }
        frame_counts[key] = frames

    states = {}
    for key, (object_name, action_name, sprite_key) in ACTIONS.items():
        state = read_action(table, object_name, action_name, sprite_key)
        max_frame = max((step["frameIndex"] for step in state["steps"]), default=-1)
        if max_frame >= frame_counts[sprite_key]:
            raise ValueError(
                f"{object_name}/{action_name} refers to frame {max_frame}, "
                f"but {sprite_key} contains {frame_counts[sprite_key]} frames"
            )
        states[key] = state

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
        "/* Lossless original Tile00 Sprite v2 map layers and ObjectTable timings. */\\n"
        "window.PPT_ORIGINAL_MAP_TILES = "
        + json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
        + ";\\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "tiles": {key: len(base64.b64decode(value["static"])) for key, value in tiles.items()},
        "states": {key: len(value["steps"]) for key, value in states.items()},
        "original_assets_untouched": True,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
