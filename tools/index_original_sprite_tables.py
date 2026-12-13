#!/usr/bin/env python3
"""Build a read-only index of original PopTag ObjectTable animation references.

The 8-byte frame records are preserved verbatim. Their internal field meanings
are intentionally not guessed until checked against the original client.
"""
from __future__ import annotations

import argparse
import json
import struct
import re
from collections import Counter
from pathlib import Path

TABLES = {
    "CharTE": "CharTE/ObjectTable/CharTEObjectTable.bin",
    "EmoTE": "EmoTE/ObjectTable/EmoTEObjectTable.bin",
    "fx": "fx/ObjectTable/ObjectTable.bin",
}


def u32(buf: bytes, at: int) -> int:
    if at < 0 or at + 4 > len(buf):
        raise ValueError(f"u32 out of bounds at 0x{at:x}")
    return struct.unpack_from("<I", buf, at)[0]


def read_string(buf: bytes, at: int) -> tuple[str, int]:
    n = u32(buf, at)
    at += 4
    if n > 4096 or at + n > len(buf):
        raise ValueError(f"string length out of bounds: {n} at 0x{at:x}")
    return buf[at:at+n].decode("latin1"), at+n


def parse_object_table(buf: bytes) -> list[dict]:
    count = u32(buf, 0)
    if count > 200_000:
        raise ValueError(f"unreasonable ObjectTable header count: {count}")
    at = 4
    headers = []
    for _ in range(count):
        name, at = read_string(buf, at)
        offset = u32(buf, at)
        at += 4
        headers.append((name, offset))

    header_end = at
    objects = []
    max_end = header_end
    for name, offset in headers:
        if offset == 0xFFFFFFFF:
            objects.append({"name": name, "category": True, "actions": []})
            continue
        p = offset
        action_count = u32(buf, p)
        p += 4
        if action_count > 100_000:
            raise ValueError(f"unreasonable action count for {name}: {action_count}")
        actions = []
        for _ in range(action_count):
            action, p = read_string(buf, p)
            resource, p = read_string(buf, p)
            frame_count = u32(buf, p)
            p += 4
            byte_count = frame_count * 8
            if frame_count > 100_000 or p + byte_count > len(buf):
                raise ValueError(
                    f"frame records out of bounds for {name}/{action}: "
                    f"{frame_count} frames at 0x{p:x}"
                )
            raw = buf[p:p+byte_count]
            p += byte_count
            actions.append({
                "action": action,
                "resource": resource,
                "frame_count": frame_count,
                "frame_records_hex": raw.hex(),
            })
        max_end = max(max_end, p)
        objects.append({"name": name, "category": False, "actions": actions})

    if max_end != len(buf):
        raise ValueError(f"ObjectTable tail mismatch: parsed_end={max_end} file_size={len(buf)}")
    return objects


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--resource", type=Path, default=Path("resource"))
    ap.add_argument("--output", type=Path, default=Path("build/original-assets/object-table-index.json"))
    args = ap.parse_args()
    root = args.resource.resolve()

    report = {
        "schema": "ppt/original-object-table-index@2",
        "original_assets_untouched": True,
        "frame_record_size": 8,
        "frame_record_semantics": "preserved raw; not decoded or renamed",
        "tables": {},
    }

    for archive, rel in TABLES.items():
        path = root / rel
        data = path.read_bytes()
        objects = parse_object_table(data)
        manifest_path = root / archive / "_idd_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        resource_layers = {}
        for entry in manifest["entries"]:
            file_rel = entry["file"].replace("\\", "/")
            stem = file_rel[:-4] if file_rel.lower().endswith(".bin") else file_rel
            match = re.match(r"^(.*)Layer(?:Static|Adjust)$", stem, re.IGNORECASE)
            if not match:
                continue
            # The A/B layer marker is part of the resource name:
            # C00-WalkDown_ALayerStatic -> C00-WalkDown_A.
            resource_name = match.group(1).casefold()
            asset_path = root / archive / file_rel
            asset_data = asset_path.read_bytes()
            words = [u32(asset_data, i) for i in range(0, min(len(asset_data), 32) - 3, 4)]
            resource_layers.setdefault(resource_name, []).append({
                "path": f"{archive}/{file_rel}",
                "size": len(asset_data),
                "sha256": entry.get("sha256"),
                "header_u32_le": words,
            })
        for obj in objects:
            for action in obj["actions"]:
                action["layer_files"] = resource_layers.get(action["resource"].casefold(), [])
        action_count = sum(len(o["actions"]) for o in objects)
        frame_count = sum(a["frame_count"] for o in objects for a in o["actions"])
        resource_refs = Counter(
            a["resource"] for o in objects for a in o["actions"]
        )
        categories = [o["name"] for o in objects if o["category"]]
        examples = [
            o for o in objects
            if not o["category"] and o["actions"]
        ][:24]
        named_examples = [
            o for o in objects
            if o["name"] in ("Character/C00_A", "Bomb/Bubble", "Character/C00_EmotionA001")
        ]
        examples_by_name = {o["name"]: o for o in examples}
        for obj in named_examples:
            examples_by_name[obj["name"]] = obj
        character_catalog = []
        if archive == "fx":
            for obj in objects:
                if not re.fullmatch(r"Character/C\\d+_[AB]", obj["name"]):
                    continue
                character_catalog.append({
                    "object": obj["name"],
                    "actions": [
                        {
                            "action": action["action"],
                            "resource": action["resource"],
                            "frame_count": action["frame_count"],
                            "layers": [
                                {
                                    "path": layer["path"],
                                    "size": layer["size"],
                                    "sha256": layer["sha256"],
                                }
                                for layer in action["layer_files"]
                            ],
                        }
                        for action in obj["actions"]
                    ],
                })

        report["tables"][archive] = {
            "path": rel,
            "character_animation_catalog": character_catalog,
            "file_size": len(data),
            "object_count": len(objects),
            "category_count": len(categories),
            "action_count": action_count,
            "frame_count": frame_count,
            "unique_resource_references": len(resource_refs),
            "top_resource_references": [
                {"resource": name, "uses": uses}
                for name, uses in resource_refs.most_common(40)
            ],
            "category_names": categories[:200],
            "sample_objects": list(examples_by_name.values()),
            "resource_layer_reference_count": sum(
                1 for o in objects for a in o["actions"] if a["layer_files"]
            ),
        }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        archive: {
            "objects": item["object_count"],
            "actions": item["action_count"],
            "frames": item["frame_count"],
            "unique_resources": item["unique_resource_references"],
            "actions_with_layer_files": item["resource_layer_reference_count"],
        }
        for archive, item in report["tables"].items()
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
