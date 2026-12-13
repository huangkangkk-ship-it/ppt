#!/usr/bin/env python3
"""Build a lossless browser bundle for an additional original PopTag character.

The original resource files are read only. LayerStatic/LayerAdjust bytes are
base64-embedded without image editing or re-encoding; the browser Sprite v2
decoder reconstructs them at runtime.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import struct
from pathlib import Path

from index_original_sprite_tables import parse_object_table

ACTIONS = {
    "blink": "00 Blink",
    "die": "01 Die",
    "faint": "02 Faint",
    "hurrah": "03 Hurrah",
    "walkLeft": "20 Walk Left",
    "walkUp": "21 Walk Up",
    "walkRight": "22 Walk Right",
    "walkDown": "23 Walk Down",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--resource", type=Path, default=Path("resource"))
    ap.add_argument("--character", default="C01")
    ap.add_argument("--output", type=Path, default=Path("web/original-characters.js"))
    args = ap.parse_args()

    if not args.character.startswith("C") or not args.character[1:].isdigit():
        raise SystemExit("--character must look like C01")
    root = args.resource.resolve()
    archive = root / "fx"
    object_table = parse_object_table((archive / "ObjectTable/ObjectTable.bin").read_bytes())
    object_name = f"Character/{args.character}_A"
    obj = next((item for item in object_table if item["name"] == object_name), None)
    if not obj:
        raise SystemExit(f"Original ObjectTable object not found: {object_name}")

    manifest = json.loads((archive / "_idd_manifest.json").read_text(encoding="utf-8"))
    entries = {entry["file"].replace("\\\\", "/").casefold(): entry for entry in manifest["entries"]}
    actions = {action["action"]: action for action in obj["actions"]}
    sprites = {}
    states = {}

    for key, action_name in ACTIONS.items():
        action = actions.get(action_name)
        if not action:
            raise SystemExit(f"Missing original action: {object_name}/{action_name}")
        resource_name = action["resource"]
        stem = resource_name + "Layer"
        layers = {}
        for kind in ("Static", "Adjust"):
            rel = (stem + kind + ".bin").replace("\\\\", "/")
            entry = entries.get(rel.casefold())
            if not entry:
                raise SystemExit(f"Missing original {kind} layer: {rel}")
            path = archive / rel
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if entry.get("sha256") and digest != entry["sha256"]:
                raise SystemExit(f"Original resource SHA-256 mismatch: {rel}")
            layers[kind.lower()] = {
                "base64": base64.b64encode(data).decode("ascii"),
                "sourcePath": f"fx/{rel}",
                "sourceSha256": digest,
            }

        raw = bytes.fromhex(action["frame_records_hex"])
        if len(raw) != action["frame_count"] * 8:
            raise SystemExit(f"Invalid original frame record length: {resource_name}")
        steps = []
        for offset in range(0, len(raw), 8):
            frame_index, delay_ticks = struct.unpack_from("<II", raw, offset)
            steps.append({"frameIndex": frame_index, "delayTicks": delay_ticks})

        sprites[key] = {
            "static": layers["static"]["base64"],
            "adjust": layers["adjust"]["base64"],
            "source": {
                "staticPath": layers["static"]["sourcePath"],
                "staticSha256": layers["static"]["sourceSha256"],
                "adjustPath": layers["adjust"]["sourcePath"],
                "adjustSha256": layers["adjust"]["sourceSha256"],
            },
        }
        states[key] = {
            "name": action_name,
            "spriteKey": key,
            "steps": steps,
        }

    bundle = {
        "schema": "ppt/original-character-bundle@1",
        "source": "krrr/BnbEmuResource",
        "character": args.character,
        "objectTable": object_name,
        "tickMs": 30,
        "sprites": sprites,
        "states": states,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        "/* Generated from untouched original resource bytes; do not edit image data. */\\n"
        "window.PPT_ORIGINAL_CHARACTERS = window.PPT_ORIGINAL_CHARACTERS || {};\\n"
        f"window.PPT_ORIGINAL_CHARACTERS[{json.dumps(args.character)}] = "
        + json.dumps(bundle, separators=(",", ":"), ensure_ascii=False)
        + ";\\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "character": args.character,
        "actions": len(sprites),
        "frames": sum(len(state["steps"]) for state in states.values()),
        "original_assets_untouched": True,
        "output": str(args.output),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
