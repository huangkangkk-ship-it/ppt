#!/usr/bin/env python3
"""Read-only probe for the original PopTag resource submodule.

This tool never rewrites or converts source assets. It inventories the original
manifests, verifies selected files against their recorded SHA-256 values, and
inspects the PACK0001 container used by selected IDDX icon files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path

SAMPLES = [
    "CharTE/IDDX/IconA06_10_0001icon.bin",
    "CharTE/CharDeco/CharDeco_A0015Down.bin",
    "CharTE/AvatarDeco/A02_10_0001_0LayerStatic.bin",
    "EmoTE/Character/C00-EmotionA001LayerStatic.bin",
    "fx/Bomb/Bubble00.bin",
    "fx/Map/Aqua01.bin",
    "CharTE/ObjectTable/CharTEObjectTable.bin",
    "EmoTE/ObjectTable/EmoTEObjectTable.bin",
    "fx/ObjectTable/ObjectTable.bin",
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_pack0001(data: bytes) -> dict:
    if not data.startswith(b"PACK0001"):
        raise ValueError("missing PACK0001 signature")
    pos = 8
    blocks = []
    while pos < len(data):
        if len(data) - pos < 8:
            raise ValueError(f"truncated block header at 0x{pos:x}")
        compressed_size, raw_size = struct.unpack_from("<II", data, pos)
        pos += 8
        if compressed_size == 0 or raw_size == 0:
            raise ValueError(f"zero-sized block at 0x{pos - 8:x}")
        end = pos + compressed_size
        if end > len(data):
            raise ValueError(
                f"block at 0x{pos - 8:x} exceeds file: {end} > {len(data)}"
            )
        raw = zlib.decompress(data[pos:end])
        if len(raw) != raw_size:
            raise ValueError(
                f"raw size mismatch at 0x{pos - 8:x}: {len(raw)} != {raw_size}"
            )
        blocks.append({
            "header_offset": pos - 8,
            "compressed_size": compressed_size,
            "raw_size": raw_size,
            "raw_sha256": sha256(raw),
            "raw_prefix_hex": raw[:32].hex(" "),
            "raw_prefix_ascii": "".join(
                chr(b) if 32 <= b < 127 else "." for b in raw[:32]
            ),
        })
        pos = end
    return {"signature": "PACK0001", "block_count": len(blocks), "blocks": blocks}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resource", type=Path, default=Path("resource"))
    parser.add_argument("--output", type=Path, default=Path("build/original-assets/asset-probe.json"))
    args = parser.parse_args()
    root = args.resource.resolve()
    if not root.is_dir():
        raise SystemExit(f"resource directory not found: {root}")

    report = {
        "schema": "ppt/original-asset-probe@1",
        "resource_root": "resource",
        "original_assets_untouched": True,
        "archives": {},
        "samples": [],
    }
    manifests = {}
    for folder in ("CharTE", "EmoTE", "fx"):
        path = root / folder / "_idd_manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        entries = manifest["entries"]
        manifests[folder] = {
            entry["file"].replace("\\", "/"): entry for entry in entries
        }
        report["archives"][folder] = {
            "schema": manifest.get("schema"),
            "entry_count": len(entries),
            "source_idd_size": manifest.get("source", {}).get("idd_size"),
            "source_idx_sha256": manifest.get("source", {}).get("idx_sha256"),
            "file_count_on_disk": sum(
                1 for p in (root / folder).rglob("*.bin") if p.is_file()
            ),
        }

    for rel in SAMPLES:
        path = root / rel
        data = path.read_bytes()
        folder = rel.split("/", 1)[0]
        manifest_entry = manifests.get(folder, {}).get(
            rel.split("/", 1)[1]
        )
        item = {
            "path": rel,
            "size": len(data),
            "sha256": sha256(data),
            "manifest_sha256": manifest_entry.get("sha256") if manifest_entry else None,
            "matches_manifest": (
                sha256(data) == manifest_entry.get("sha256")
                if manifest_entry else None
            ),
            "prefix_hex": data[:32].hex(" "),
        }
        if data.startswith(b"PACK0001"):
            item["container"] = parse_pack0001(data)
        else:
            words = [
                struct.unpack_from("<I", data, i)[0]
                for i in range(0, min(len(data), 32) - 3, 4)
            ]
            item["header_u32_le"] = words
            item["format_status"] = "binary frame/object data; renderer format not decoded yet"
        report["samples"].append(item)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(args.output),
        "archives": report["archives"],
        "sample_count": len(report["samples"]),
        "pack0001_samples": sum("container" in x for x in report["samples"]),
        "manifest_hash_checks": sum(x.get("matches_manifest") is True for x in report["samples"]),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
