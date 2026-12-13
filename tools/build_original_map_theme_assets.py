#!/usr/bin/env python3
"""Losslessly collect every Sprite v2 tile layer referenced by original map templates."""
from __future__ import annotations
import argparse, base64, hashlib, json, re, struct
from pathlib import Path
from build_original_map_layout import read_object_names, read_tile_info, decode_map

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
                if object_id >= 0 and object_id < len(object_names):
                    name = object_names[object_id]
                    if name.startswith("Tile") and "/" in name:
                        referenced.add(name)
    sprites, missing = {}, []
    total_original_bytes = 0
    for name in sorted(referenced):
        object_group, leaf = name.split("/", 1)
        theme = object_group.split("_", 1)[0]
        if "/" in leaf or not re.fullmatch(r"[A-Za-z0-9_ -]+", leaf):
            missing.append({"object": name, "reason": "unsupported resource path"})
            continue
        rel = f"{theme}/{leaf}.bin"
        if rel.casefold() not in entries:
            rel = by_theme_and_stem.get((theme.casefold(), norm(leaf)), rel)
        path = fx / rel
        meta = entries.get(rel.casefold())
        if not path.is_file() or meta is None:
            missing.append({"object": name, "resource": rel, "reason": "sprite file not found"})
            continue
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != meta["sha256"]:
            raise ValueError(f"Source SHA-256 mismatch: {rel}")
        if len(raw) < 16:
            missing.append({"object": name, "resource": rel, "reason": "not a Sprite v2 file"})
            continue
        frame_count, version, atlas_count = struct.unpack_from("<3I", raw)
        if version != 2 or frame_count < 1 or atlas_count < 1:
            missing.append({"object": name, "resource": rel, "reason": "unsupported sprite header"})
            continue
        total_original_bytes += len(raw)
        sprites[name] = {"static": base64.b64encode(raw).decode("ascii"), "adjust": None, "source": f"fx/{rel}", "sha256": digest, "frameCount": frame_count}
    bundle = {
        "schema": "ppt/original-map-theme-assets@1", "source": "krrr/BnbEmuResource",
        "referencedObjectCount": len(referenced), "spriteCount": len(sprites),
        "missingCount": len(missing), "totalOriginalBytes": total_original_bytes, "sprites": sprites, "missing": missing,
        "original_assets_untouched": True,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("/* Lossless Sprite v2 layers referenced by original map templates. */\nwindow.PPT_ORIGINAL_MAP_THEME_ASSETS = " + json.dumps(bundle, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(json.dumps({"referenced_objects": len(referenced), "sprite_count": len(sprites), "missing_count": len(missing), "total_original_bytes": total_original_bytes, "missing_sample": missing[:30], "original_assets_untouched": True}, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
