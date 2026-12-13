#!/usr/bin/env python3
"""Losslessly package selected original Tile00 Sprite v2 map layers."""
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
BOX_BROKEN = {
    "name": "Broken",
    "spriteKey": "box",
    "steps": [{"frameIndex": frame, "delayTicks": 1} for frame in range(1, 8)],
}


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

    bundle = {
        "schema": "ppt/original-map-tile-bundle@1",
        "source": "krrr/BnbEmuResource",
        "theme": "Tile00",
        "tickMs": 30,
        "tiles": tiles,
        "states": {"boxBroken": BOX_BROKEN},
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
        "box_break_frames": [step["frameIndex"] for step in BOX_BROKEN["steps"]],
        "original_assets_untouched": True,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
