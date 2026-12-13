#!/usr/bin/env python3
"""Read-only structural comparison of original sprite layer and packed icon data.

No source asset is rewritten. Unknown integer fields are reported without
assigning guessed meanings.
"""
from __future__ import annotations
import argparse, hashlib, json, struct, zlib
from pathlib import Path

LAYER_PAIRS = {
    "CharTE": ("AvatarDeco/A09_21_3009_0LayerStatic.bin", "AvatarDeco/A09_21_3009_0LayerAdjust.bin"),
    "EmoTE": ("Character/C06-EmotionG001LayerStatic.bin", "Character/C06-EmotionG001LayerAdjust.bin"),
    "fx": ("Character/C00-Start_ALayerStatic.bin", "Character/C00-Start_ALayerAdjust.bin"),
}
PACK_SAMPLE = "CharTE/IDDX/IconA06_10_0001icon.bin"
KNOWN_MAGICS = (b"\\x89PNG\\r\\n\\x1a\\n", b"BM", b"DDS ", b"GIF8", b"PK\\x03\\x04", b"RIFF")

def words(data, limit=128):
    return [struct.unpack_from("<I", data, i)[0] for i in range(0, min(len(data), limit) - 3, 4)]

def digest(data):
    return hashlib.sha256(data).hexdigest()

def layer_info(path, data):
    return {
        "path": str(path), "size": len(data), "sha256": digest(data),
        "first_128_hex": data[:128].hex(" "),
        "first_32_u32_le": words(data, 128),
        "prefix_16": data[:16].hex(),
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--resource", type=Path, default=Path("resource"))
    ap.add_argument("--output", type=Path, default=Path("build/original-assets/layer-layout-probe.json"))
    args = ap.parse_args()
    root = args.resource.resolve()
    report = {"schema":"ppt/original-layer-layout-probe@1",
              "original_assets_untouched":True,
              "field_semantics":"unknown; values are raw little-endian observations",
              "layer_pairs":{}, "packed_icon":{}}
    for group, pair in LAYER_PAIRS.items():
        a_path, b_path = (root/group/name for name in pair)
        a, b = a_path.read_bytes(), b_path.read_bytes()
        common = 0
        while common < min(len(a),len(b)) and a[common] == b[common]:
            common += 1
        diffs = [i for i,(x,y) in enumerate(zip(a,b)) if x != y]
        report["layer_pairs"][group] = {
            "static":layer_info(a_path,a), "adjust":layer_info(b_path,b),
            "common_prefix_bytes":common,
            "different_byte_count_in_overlap":len(diffs),
            "first_40_difference_offsets":diffs[:40],
            "same_length":len(a)==len(b),
        }
    icon_path = root/PACK_SAMPLE
    raw = icon_path.read_bytes()
    if not raw.startswith(b"PACK0001"):
        raise ValueError("expected PACK0001 icon sample")
    p=8; blocks=[]
    while p<len(raw):
        if p+8>len(raw): raise ValueError("truncated PACK0001 header")
        clen,rlen=struct.unpack_from("<II",raw,p); p+=8
        end=p+clen
        if not clen or end>len(raw): raise ValueError("invalid PACK0001 block size")
        decoded=zlib.decompress(raw[p:end])
        if len(decoded)!=rlen: raise ValueError("PACK0001 uncompressed size mismatch")
        signatures=[m.decode("latin1") for m in KNOWN_MAGICS if decoded.startswith(m)]
        blocks.append({
            "index":len(blocks),"compressed_size":clen,"raw_size":len(decoded),
            "raw_sha256":digest(decoded),"prefix_hex":decoded[:96].hex(" "),
            "first_24_u32_le":words(decoded,96),"known_file_signatures":signatures,
            "contains_ascii_strings":[s for s in ("PNG","DDS","ARGB","RGBA","BGRA","JPEG","BMP") if s.encode() in decoded[:256]],
        })
        p=end
    report["packed_icon"]={"path":PACK_SAMPLE,"size":len(raw),"block_count":len(blocks),"blocks":blocks}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\\n",encoding="utf-8")
    print(json.dumps({
        "output":str(args.output),
        "layers":{g:{"static_bytes":v["static"]["size"],"adjust_bytes":v["adjust"]["size"],
                     "common_prefix_bytes":v["common_prefix_bytes"],
                     "first_dwords":v["static"]["first_32_u32_le"][:8]}
                  for g,v in report["layer_pairs"].items()},
        "packed_icon":{"blocks":len(blocks),"raw_sizes":[x["raw_size"] for x in blocks],
                       "prefixes":[x["prefix_hex"][:95] for x in blocks]}
    },ensure_ascii=False,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
