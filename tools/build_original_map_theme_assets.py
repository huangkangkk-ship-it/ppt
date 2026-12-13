#!/usr/bin/env python3
"""Losslessly collect original Sprite v2 resources referenced by all map ObjectTable actions."""
from __future__ import annotations
import argparse, base64, hashlib, json, re, struct
from pathlib import Path
from build_original_map_layout import read_object_names, read_tile_info, decode_map
from build_original_map_tiles import read_leaf_actions

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resource", type=Path, default=Path("resource"))
    parser.add_argument("--output", type=Path, default=Path("web/original-map-theme-assets.js"))
    args = parser.parse_args()
    fx = args.resource / "fx"
    object_raw = (fx / "ObjectTable" / "ObjectTable.bin").read_bytes()
    tile_raw = (fx / "TileInfo" / "TileInfoList.bin").read_bytes()
    object_names = read_object_names(object_raw)
    tile_info = read_tile_info(tile_raw)
    manifest = json.loads((fx / "_idd_manifest.json").read_text(encoding="utf-8"))
    entries = {e["file"].replace("\\\\", "/").casefold(): e for e in manifest["entries"]}
    by_original_name = {e["name"]: e for e in manifest["entries"] if e.get("name")}
    def norm(value: str) -> str:
        return re.sub(r"[^a-z0-9]", "", value.casefold())
    by_theme_and_stem = {}
    for entry in manifest["entries"]:
        rel = entry["file"].replace("\\\\", "/")
        if "/" in rel:
            folder, filename = rel.rsplit("/", 1)
            by_theme_and_stem[(folder.casefold(), norm(Path(filename).stem))] = rel
    referenced = set()
    for map_path in (fx / "Map").glob("*.bin"):
        decoded = decode_map(map_path.read_bytes(), object_names, tile_info, require_sprite_mapping=False)
        for cell in decoded["cells"]:
            for object_id in (cell["groundObjectId"], cell["blockObjectId"]):
                if 0 <= object_id < len(object_names):
                    name = object_names[object_id]
                    if name.startswith("Tile") and "/" in name:
                        referenced.add(name)

    resources, objects, missing = {}, {}, []
    total_original_bytes = 0
    def load_resource(resource_name: str):
        nonlocal total_original_bytes
        original_name = resource_name.replace("\\\\", "/")
        named_entry = by_original_name.get(original_name)
        resource_name = resource_name.strip().replace("\\\\", "/")
        rel = resource_name if resource_name.casefold().endswith(".bin") else resource_name + ".bin"
        rel = rel.replace("\\\\", "/")
        meta = named_entry or entries.get(rel.casefold())
        if meta is not None:
            rel = meta["file"].replace("\\\\", "/")
        if meta is None and "/" in rel:
            folder, filename = rel.rsplit("/", 1)
            rel = by_theme_and_stem.get((folder.casefold(), norm(Path(filename).stem)), rel)
            meta = entries.get(rel.casefold())
        if meta is not None:
            rel = meta["file"].replace("\\\\", "/")
        path = fx / rel
        if meta is None or not path.is_file():
            return None
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != meta["sha256"]:
            raise ValueError(f"Source SHA-256 mismatch: {rel}")
        if len(raw) < 16:
            return None
        frame_count, version, atlas_count = struct.unpack_from("<3I", raw)
        if version != 2 or frame_count < 1 or atlas_count < 1:
            return None
        if rel not in resources:
            total_original_bytes += len(raw)
            resources[rel] = {
                "static": base64.b64encode(raw).decode("ascii"),
                "adjust": None, "source": f"fx/{rel}", "sha256": digest,
                "frameCount": frame_count,
            }
        return rel

    for object_name in sorted(referenced):
        object_actions = {}
        try:
            actions = read_leaf_actions(object_raw, object_name)
        except Exception:
            actions = {}
        for action_name, action in actions.items():
            rel = load_resource(action["resource"])
            if rel is None:
                missing.append({"object": object_name, "action": action_name, "resource": action["resource"], "reason": "action sprite resource not found or unsupported"})
                continue
            if any(step["frameIndex"] >= resources[rel]["frameCount"] for step in action["steps"]):
                missing.append({"object": object_name, "action": action_name, "resource": rel, "reason": "ObjectTable frame index outside Sprite v2 frame table"})
                continue
            object_actions[action_name] = {"resource": rel, "steps": action["steps"]}
        if not object_actions:
            object_group, leaf = object_name.split("/", 1)
            theme = object_group.split("_", 1)[0]
            fallback = load_resource(f"{theme}/{leaf}")
            if fallback:
                object_actions["Default"] = {"resource": fallback, "steps": []}
            else:
                missing.append({"object": object_name, "reason": "no usable ObjectTable action or direct Sprite v2 resource"})
        objects[object_name] = object_actions

    bundle = {
        "schema": "ppt/original-map-theme-assets@2", "source": "krrr/BnbEmuResource",
        "referencedObjectCount": len(referenced), "spriteCount": len(resources),
        "missingCount": len(missing), "totalOriginalBytes": total_original_bytes,
        "resources": resources, "objects": objects, "missing": missing,
        "original_assets_untouched": True,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("/* Lossless original Sprite v2 layers and ObjectTable actions for map objects. */\nwindow.PPT_ORIGINAL_MAP_THEME_ASSETS = " + json.dumps(bundle, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(json.dumps({
        "referenced_objects": len(referenced), "sprite_count": len(resources),
        "missing_count": len(missing), "total_original_bytes": total_original_bytes,
        "missing_sample": missing[:30], "original_assets_untouched": True,
    }, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
