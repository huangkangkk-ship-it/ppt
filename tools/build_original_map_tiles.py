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


def read_box_broken_state(data: bytes, box_frame_count: int) -> dict:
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
    offset = next((value for name, value in entries if name == "Tile00_Box/BoxGray"), None)
    if offset is None or offset == 0xFFFFFFFF:
        raise ValueError("Missing Tile00_Box/BoxGray ObjectTable leaf")
    pos = offset
    action_count = u32(data, pos)
    pos += 4
    for _ in range(action_count):
        action, pos = read_string(data, pos)
        resource, pos = read_string(data, pos)
        frame_count = u32(data, pos)
        pos += 4
        if frame_count > 16384 or pos + frame_count * 8 > len(data):
            raise ValueError("Invalid BoxGray action frame records")
        steps = []
        for _ in range(frame_count):
            frame_index, delay_ticks = struct.unpack_from("<Ii", data, pos)
            pos += 8
            steps.append({"frameIndex": frame_index, "delayTicks": delay_ticks})
        if action == "Broken":
            if resource != "Tile00/BoxGray":
                raise ValueError(f"Unexpected BoxGray Broken resource: {resource}")
            if not steps or any(step["frameIndex"] >= box_frame_count for step in steps):
                raise ValueError("BoxGray Broken action references an invalid Sprite v2 frame")
            return {"name": action, "spriteKey": "box", "steps": steps}
    raise ValueError("Missing original Tile00 BoxGray Broken action")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resource", type=Path, default=Path("resource"))
    parser.add_argument("--output", type=Path, default=Path("web/original-map-tiles.js"))
    args = parser.parse_args()

    tiles = {}
    for key, relative in TILES.items():
        path = args.resource / relative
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

    object_table = (args.resource / "fx/ObjectTable/ObjectTable.bin").read_bytes()
    box_frame_count = struct.unpack_from("<I", (args.resource / TILES["box"]).read_bytes())[0]
    bundle = {
        "schema": "ppt/original-map-tile-bundle@1",
        "source": "krrr/BnbEmuResource",
        "theme": "Tile00",
        "tickMs": 30,
        "tiles": tiles,
        "states": {"boxBroken": read_box_broken_state(object_table, box_frame_count)},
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
        "tiles": {key: len(base64.b64decode(value["static"])) for key, value in tiles.items()},
        "box_broken_frames": [step["frameIndex"] for step in bundle["states"]["boxBroken"]["steps"]],
        "original_assets_untouched": True,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
