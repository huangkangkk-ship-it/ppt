#!/usr/bin/env python3
"""Inspect original PopTag frame records and linked layer headers, read-only.

This deliberately reports both DWORDs as raw values and does not label either
field as a duration, frame number, coordinate, or pivot until confirmed.
"""
from __future__ import annotations
import argparse, hashlib, json, struct
from pathlib import Path

TABLES = {
    "CharTE": "CharTE/ObjectTable/CharTEObjectTable.bin",
    "EmoTE": "EmoTE/ObjectTable/EmoTEObjectTable.bin",
    "fx": "fx/ObjectTable/ObjectTable.bin",
}
TARGETS = {
    "fx": ("Character/C00_A", "Walk Down"),
    "CharTE": ("Character/C00_A", "Walk Down"),
    "EmoTE": ("Character/C00_EmotionA001", "Stand"),
}

def u32(b, p): return struct.unpack_from("<I", b, p)[0]
def read_s(b, p):
    n=u32(b,p); p+=4
    if n>4096 or p+n>len(b): raise ValueError("bad string length")
    return b[p:p+n].decode("latin1"), p+n

def parse_table(b):
    count=u32(b,0); p=4; headers=[]
    if count>200000: raise ValueError("bad object count")
    for _ in range(count):
        name,p=read_s(b,p); off=u32(b,p); p+=4; headers.append((name,off))
    objects=[]
    for name,off in headers:
        if off==0xffffffff: continue
        q=off; n=u32(b,q); q+=4; acts=[]
        if n>100000: raise ValueError("bad action count")
        for _ in range(n):
            action,q=read_s(b,q); resource,q=read_s(b,q)
            fc=u32(b,q); q+=4
            if fc>100000 or q+fc*8>len(b): raise ValueError("bad frame list")
            raw=b[q:q+fc*8]; q+=fc*8
            frames=[{"raw_hex":raw[i:i+8].hex(),
                     "word0_u32_le":u32(raw,i),
                     "word1_u32_le":u32(raw,i+4)} for i in range(0,len(raw),8)]
            acts.append({"action":action,"resource":resource,"frame_count":fc,"frames":frames})
        objects.append({"name":name,"actions":acts})
    return objects

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--resource",type=Path,default=Path("resource"))
    ap.add_argument("--output",type=Path,default=Path("build/original-assets/frame-record-probe.json"))
    a=ap.parse_args(); root=a.resource.resolve()
    report={"schema":"ppt/original-frame-record-probe@1","original_assets_untouched":True,
            "field_semantics":"unknown; raw values only","samples":{}}
    for group,rel in TABLES.items():
        objs=parse_table((root/rel).read_bytes())
        target_name,target_action=TARGETS[group]
        found=next((o for o in objs if o["name"]==target_name),None)
        if found is None and group=="EmoTE":
            found=next((o for o in objs if o["name"].startswith("Character/") and o["actions"]),None)
        act=next((x for x in found["actions"] if x["action"]==target_action),None) if found else None
        if act is None and found and found["actions"]: act=found["actions"][0]
        if act is None: raise ValueError(f"sample action not found for {group}")
        manifest=json.loads((root/group/"_idd_manifest.json").read_text())
        by_name={e["file"].replace("\\","/").casefold():e for e in manifest["entries"]}
        linked=[]
        for suffix in ("LayerStatic","LayerAdjust"):
            path=group+"/"+act["resource"]+suffix+".bin"
            f=root/path
            if not f.is_file(): continue
            data=f.read_bytes(); entry=by_name.get((act["resource"]+suffix+".bin").casefold())
            words=[u32(data,i) for i in range(0,min(len(data),64)-3,4)]
            linked.append({"path":path,"size":len(data),"sha256":hashlib.sha256(data).hexdigest(),
                           "manifest_sha256":entry.get("sha256") if entry else None,
                           "matches_manifest":hashlib.sha256(data).hexdigest()==entry.get("sha256") if entry else None,
                           "first_64_bytes_hex":data[:64].hex(),"first_16_u32_le":words})
        report["samples"][group]={"object":found["name"],"action":act["action"],
            "resource":act["resource"],"frame_count":act["frame_count"],
            "frames":act["frames"],"linked_layers":linked}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({g:{"object":s["object"],"action":s["action"],"resource":s["resource"],
        "frames":s["frame_count"],"linked_layers":len(s["linked_layers"]),
        "integrity_checks":sum(x["matches_manifest"] is True for x in s["linked_layers"])}
        for g,s in report["samples"].items()},ensure_ascii=False,indent=2))
if __name__=="__main__": main()
