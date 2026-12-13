#!/usr/bin/env python3
"""Inventory likely original level/map resources without changing source assets.

The resource submodule is treated as read-only. This probe identifies candidate
level files by extension/path, records hashes and headers, and extracts only
printable strings to help locate the original level layout format.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

EXTENSIONS = {".ssd", ".ssm", ".map", ".lvl", ".lev", ".stage", ".room", ".xml", ".ini", ".json"}
NAME_HINTS = re.compile(r"(map|level|stage|room|field|world|tile|mission|scene)", re.I)
STRING_RE = re.compile(rb"[\x20-\x7e]{4,}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--resource", type=Path, default=Path("resource"))
    ap.add_argument("--output", type=Path, default=Path("build/original-assets/level-resource-inventory.json"))
    ap.add_argument("--max-samples", type=int, default=80)
    args = ap.parse_args()
    root = args.resource.resolve()
    if not root.is_dir():
        raise SystemExit(f"resource directory not found: {root}")

    candidates = []
    scanned = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        scanned += 1
        rel = path.relative_to(root).as_posix()
        if path.suffix.lower() not in EXTENSIONS and not NAME_HINTS.search(path.name):
            continue
        size = path.stat().st_size
        if size == 0:
            continue
        raw = path.read_bytes()
        strings = [m.group().decode("ascii", "replace") for m in STRING_RE.finditer(raw)]
        candidates.append({
            "path": rel,
            "size": size,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "extension": path.suffix.lower(),
            "header_hex": raw[:64].hex(),
            "printable_strings": strings[:24],
            "string_count": len(strings),
        })

    candidates.sort(key=lambda x: (0 if x["extension"] in EXTENSIONS else 1, x["path"].casefold()))
    report = {
        "schema": "ppt/original-level-resource-inventory@1",
        "source": "krrr/BnbEmuResource",
        "original_assets_untouched": True,
        "method": "read-only filename/extension scan, SHA-256, first 64 bytes, printable ASCII strings",
        "files_scanned": scanned,
        "candidate_count": len(candidates),
        "candidates": candidates[:max(args.max_samples, 1)],
        "truncated": len(candidates) > max(args.max_samples, 1),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "files_scanned": scanned,
        "candidate_count": len(candidates),
        "reported": len(report["candidates"]),
        "top_candidates": [{"path": x["path"], "size": x["size"], "sha256": x["sha256"][:16]} for x in report["candidates"][:20]],
        "original_assets_untouched": True,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
