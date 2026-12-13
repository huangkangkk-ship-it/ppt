#!/usr/bin/env python3
"""Build lossless original pickup sprites from the read-only resource submodule."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import struct
from pathlib import Path

ITEMS = {
    "power": "Item/Fire.bin",
    "speed": "Item/Roller.bin",
    "extra": "Item/Bomb.bin",
}


def read_item_rules(raw: bytes) -> dict:
    if len(raw) < 12:
        raise ValueError("ItemAttr is shorter than its header")
    header_drop_percent, _reserved, ship_count = struct.unpack_from("<3i", raw, 0)
    if ship_count < 0 or ship_count > 4096:
        raise ValueError(f"Invalid ItemAttr ship count: {ship_count}")
    pos = 12
    for _ in range(ship_count):
        _ship_id = struct.unpack_from("<i", raw, pos)[0]
        name_size = struct.unpack_from("<i", raw, pos + 4)[0]
        pos += 8
        if name_size < 0 or name_size > 256 or pos + name_size + 32 > len(raw):
            raise ValueError("Invalid ItemAttr ship record")
        pos += name_size + 32  # name plus tier/speed/track and five reserved ints

    items = []
    while pos < len(raw):
        if pos + 4 > len(raw):
            raise ValueError("Truncated ItemAttr item name length")
        name_size = struct.unpack_from("<i", raw, pos)[0]
        pos += 4
        if name_size <= 0 or name_size > 256 or pos + name_size + 4 > len(raw):
            raise ValueError(f"Invalid ItemAttr item name length: {name_size}")
        name = raw[pos:pos + name_size].decode("latin1").split(chr(0), 1)[0]
        pos += name_size
        resource_size = struct.unpack_from("<i", raw, pos)[0]
        pos += 4
        if resource_size <= 0 or resource_size > 256 or pos + resource_size + 32 > len(raw):
            raise ValueError(f"Invalid ItemAttr resource name length: {resource_size}")
        resource = raw[pos:pos + resource_size].decode("latin1").split(chr(0), 1)[0]
        pos += resource_size
        weight, pocket_count, action, param0, param1, _reserved0, _reserved1, extra = struct.unpack_from("<8i", raw, pos)
        pos += 32
        items.append({
            "itemType": len(items),
            "name": name,
            "resource": resource,
            "weight": weight,
            "pocketCount": pocket_count,
            "action": action,
            "param0": param0,
            "param1": param1,
            "extra": extra,
        })
    return {
        "headerDropPercent": header_drop_percent,
        "poolSize": 32768,
        "maxPoolCursor": 32767,
        "emptyItem": 255,
        "items": items,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resource", type=Path, default=Path("resource"))
    parser.add_argument("--output", type=Path, default=Path("web/original-items.js"))
    args = parser.parse_args()

    root = args.resource.resolve() / "fx"
    manifest = json.loads((root / "_idd_manifest.json").read_text(encoding="utf-8"))
    entries = {entry["file"].replace("\\", "/").casefold(): entry for entry in manifest["entries"]}
    sprites = {}
    for key, relative in ITEMS.items():
        path = root / relative
        raw = path.read_bytes()
        entry = entries.get(relative.casefold())
        if entry is None:
            raise ValueError(f"Missing manifest entry for {relative}")
        digest = hashlib.sha256(raw).hexdigest()
        if digest != entry["sha256"]:
            raise ValueError(f"Original SHA-256 mismatch for {relative}")
        if len(raw) < 16:
            raise ValueError(f"Short Sprite v2 file: {relative}")
        frame_count, version, atlas_count = struct.unpack_from("<3I", raw)
        if version != 2 or frame_count < 1 or atlas_count < 1:
            raise ValueError(f"Invalid Sprite v2 header: {relative}")
        sprites[key] = {
            "static": base64.b64encode(raw).decode("ascii"),
            "adjust": None,
            "source": f"fx/{relative}",
            "sha256": digest,
        }

    item_attr_path = root / "Attr" / "ItemAttr.bin"
    item_attr_raw = item_attr_path.read_bytes()
    item_attr_entry = entries.get("Attr/ItemAttr.bin".casefold())
    if item_attr_entry is None or hashlib.sha256(item_attr_raw).hexdigest() != item_attr_entry["sha256"]:
        raise ValueError("Original ItemAttr.bin SHA-256 mismatch")
    item_rules = read_item_rules(item_attr_raw)
    item_rules["source"] = "fx/Attr/ItemAttr.bin"
    item_rules["sha256"] = item_attr_entry["sha256"]
    item_rules["sourceData"] = base64.b64encode(item_attr_raw).decode("ascii")

    bundle = {
        "schema": "ppt/original-item-sprites@1",
        "source": "krrr/BnbEmuResource",
        "sprites": sprites,
        "itemRules": item_rules,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        "/* Lossless original PopTag pickup sprites; source bytes and manifest SHA-256 retained. */\n"
        "window.PPT_ORIGINAL_ITEMS = "
        + json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
        + ";\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "sprites": {key: {"bytes": len(base64.b64decode(value["static"])), "sha256": value["sha256"]} for key, value in sprites.items()},
        "item_rules": {"count": len(item_rules["items"]), "positive_weight_count": sum(1 for item in item_rules["items"] if item["weight"] > 0), "sha256": item_rules["sha256"]},
        "original_assets_untouched": True,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
