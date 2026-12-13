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
    "power": "Item/MaxPower.bin",
    "speed": "Item/Skate.bin",
    "extra": "Item/Bomb.bin",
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

    bundle = {
        "schema": "ppt/original-item-sprites@1",
        "source": "krrr/BnbEmuResource",
        "sprites": sprites,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        "/* Lossless original PopTag pickup sprites; source bytes and manifest SHA-256 retained. */\\n"
        "window.PPT_ORIGINAL_ITEMS = "
        + json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
        + ";\\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "sprites": {key: {"bytes": len(base64.b64decode(value["static"])), "sha256": value["sha256"]} for key, value in sprites.items()},
        "original_assets_untouched": True,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
