#!/usr/bin/env python3
"""Build lossless browser bundles for additional original BnB characters.

Only the original Sprite v2 layer files and ObjectTable frame/timing records
are copied into the generated JavaScript. No pixels, palettes, or timings are
rewritten. The source resource submodule remains read-only.
"""
from __future__ import annotations

import argparse
import base64
import json
import struct
from pathlib import Path

STATE_KEYS = {
    "00 blink": "blink",
    "01 die": "die",
    "02 faint": "faint",
    "03 hurrah": "hurrah",
    "20 walk left": "walkLeft",
    "21 walk up": "walkUp",
    "22 walk right": "walkRight",
    "23 walk down": "walkDown",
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


def read_character_states(data: bytes, object_name: str) -> list[dict]:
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
    match = next((offset for name, offset in entries if name == object_name), None)
    if match is None or match == 0xFFFFFFFF:
        raise ValueError(f"Missing ObjectTable leaf {object_name}")
    pos = match
    state_count = u32(data, pos)
    pos += 4
    if state_count > 4096:
        raise ValueError(f"Unreasonable state count for {object_name}")
    states = []
    for _ in range(state_count):
        name, pos = read_string(data, pos)
        sprite_path, pos = read_string(data, pos)
        frame_count = u32(data, pos)
        pos += 4
        if frame_count > 16384 or pos + frame_count * 8 > len(data):
            raise ValueError(f"Invalid frame records in {object_name}/{name}")
        steps = []
        for _ in range(frame_count):
            frame_index, delay_ticks = struct.unpack_from("<Ii", data, pos)
            pos += 8
            steps.append({"frameIndex": frame_index, "delayTicks": delay_ticks})
        states.append({"name": name, "sprite_path": sprite_path, "steps": steps})
    return states


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resource", type=Path, default=Path("resource"))
    parser.add_argument("--output", type=Path, default=Path("web/original-characters.js"))
    parser.add_argument("--characters", nargs="+", default=["C01", "C02", "C03"])
    args = parser.parse_args()

    root = args.resource.resolve()
    fx_root = root / "fx"
    table_path = fx_root / "ObjectTable" / "ObjectTable.bin"
    manifest_path = fx_root / "_idd_manifest.json"
    table = table_path.read_bytes()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files = {}
    manifest_by_path = {}
    for entry in manifest["entries"]:
        relative = entry["file"].replace("\\", "/")
        files[relative.casefold()] = fx_root / relative
        manifest_by_path[relative.casefold()] = entry

    output = {
        "schema": "ppt/original-character-bundles@1",
        "source": "krrr/BnbEmuResource",
        "objectTable": "fx/ObjectTable/ObjectTable.bin",
        "tickMs": 30,
        "characters": {},
        "original_assets_untouched": True,
    }

    for character in args.characters:
        if not character.startswith("C") or not character[1:].isdigit():
            raise ValueError(f"Invalid character ID: {character}")
        object_name = f"Character/{character}_A"
        states = read_character_states(table, object_name)
        sprite_map = {}
        state_map = {}
        for state in states:
            key = STATE_KEYS.get(state["name"].casefold())
            if not key:
                continue
            if key in state_map:
                raise ValueError(f"Duplicate animation state {character}/{key}")
            base = state["sprite_path"].replace("\\", "/")
            static_rel = (base + "LayerStatic.bin").casefold()
            adjust_rel = (base + "LayerAdjust.bin").casefold()
            static_path = files.get(static_rel)
            adjust_path = files.get(adjust_rel)
            static_meta = manifest_by_path.get(static_rel)
            adjust_meta = manifest_by_path.get(adjust_rel)
            if static_path is None or not static_path.is_file() or static_meta is None:
                raise FileNotFoundError(f"Missing original static layer: fx/{base}LayerStatic.bin")
            static_bytes = static_path.read_bytes()
            if len(static_bytes) < 16:
                raise ValueError(f"Short Sprite v2 layer: {static_path}")
            static_frames, version = struct.unpack_from("<II", static_bytes)
            if version != 2 or not static_frames:
                raise ValueError(f"Invalid Sprite v2 header: {static_path}")
            max_frame = max((step["frameIndex"] for step in state["steps"]), default=-1)
            if max_frame >= static_frames:
                raise ValueError(
                    f"{character}/{state['name']} refers to frame {max_frame}, "
                    f"but {static_path} contains {static_frames} frames"
                )
            adjust_bytes = adjust_path.read_bytes() if adjust_path and adjust_path.is_file() else None
            sprite_map[key] = {
                "static": base64.b64encode(static_bytes).decode("ascii"),
                "adjust": base64.b64encode(adjust_bytes).decode("ascii") if adjust_bytes else None,
                "source": f"fx/{base}LayerStatic.bin",
                "staticSha256": static_meta["sha256"],
                "adjustSha256": adjust_meta["sha256"] if adjust_bytes and adjust_meta else None,
            }
            state_map[key] = {
                "name": state["name"],
                "spriteKey": key,
                "steps": state["steps"],
            }

        missing = sorted(set(STATE_KEYS.values()) - set(state_map))
        if missing:
            raise ValueError(f"{object_name} missing required original states: {', '.join(missing)}")
        output["characters"][character] = {
            "schema": "ppt/original-sprite-bundle@1",
            "source": "krrr/BnbEmuResource",
            "character": character,
            "objectTable": object_name,
            "tickMs": 30,
            "states": state_map,
            "sprites": sprite_map,
        }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        "/* Lossless original BnB character Sprite v2 layers and ObjectTable timings. */\n"
        "window.PPT_ORIGINAL_CHARACTERS = "
        + json.dumps(output["characters"], ensure_ascii=False, separators=(",", ":"))
        + ";\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "characters": {
            key: {
                "states": len(value["states"]),
                "sprites": len(value["sprites"]),
                "sprite_bytes": sum(
                    len(base64.b64decode(sprite["static"]))
                    + (len(base64.b64decode(sprite["adjust"])) if sprite["adjust"] else 0)
                    for sprite in value["sprites"].values()
                ),
            }
            for key, value in output["characters"].items()
        },
        "output": str(args.output),
        "original_assets_untouched": True,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
