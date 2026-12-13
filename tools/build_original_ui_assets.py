#!/usr/bin/env python3
"""Bundle untouched original FX login/lobby/room UI sprites for the browser."""
from __future__ import annotations
import argparse, base64, hashlib, json, re, struct
from pathlib import Path
from index_original_sprite_tables import parse_object_table

PREFIXES=("LoginStage/","SelectServerStage/","Lobby/","Prepare/","GlobalUI/","Etc/")
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--resource",type=Path,default=Path("resource"))
    ap.add_argument("--output",type=Path,default=Path("web/original-ui-assets.js"))
    args=ap.parse_args()
    root=args.resource.resolve(); archive=root/"fx"
    objects=parse_object_table((archive/"ObjectTable/ObjectTable.bin").read_bytes())
    manifest=json.loads((archive/"_idd_manifest.json").read_text(encoding="utf-8"))
    entries={x["file"].replace("\\\\","/").casefold():x for x in manifest["entries"]}
    bundle={}
    missing=[]
    samples=[]
    matched_names=[]
    for obj in objects:
        name=obj["name"]
        if obj["category"] or not name.startswith(PREFIXES) or not obj["actions"]: continue
        matched_names.append(name)
        if len(samples)<16: samples.append({"name":name,"resource":obj["actions"][0]["resource"],"action":obj["actions"][0]["action"]})
        # Prefer the original neutral/default action; otherwise preserve first listed action.
        action=next((a for a in obj["actions"] if a["action"].startswith("00 ")),obj["actions"][0])
        resource_name=action["resource"].replace("\\\\","/")
        direct_rel=(resource_name+".bin").replace("\\\\","/")
        direct_entry=entries.get(direct_rel.casefold())
        layers={}
        source={}
        if direct_entry:
            direct_data=(archive/direct_rel).read_bytes()
            digest=hashlib.sha256(direct_data).hexdigest()
            if direct_entry.get("sha256") and digest!=direct_entry["sha256"]: raise SystemExit("SHA-256 mismatch: "+direct_rel)
            layers["static"]=base64.b64encode(direct_data).decode("ascii")
            source={"staticPath":"fx/"+direct_rel,"staticSha256":digest,"adjustPath":None}
        else:
            stem=resource_name+"Layer"
            for kind in ("Static","Adjust"):
                rel=(stem+kind+".bin").replace("\\\\","/")
                entry=entries.get(rel.casefold())
                if not entry:
                    if kind=="Static": missing.append(rel)
                    continue
                data=(archive/rel).read_bytes()
                digest=hashlib.sha256(data).hexdigest()
                if entry.get("sha256") and digest!=entry["sha256"]: raise SystemExit("SHA-256 mismatch: "+rel)
                layers[kind.lower()]=base64.b64encode(data).decode("ascii")
                source[kind.lower()+"Path"]="fx/"+rel
                source[kind.lower()+"Sha256"]=digest
        if "static" not in layers: continue
        key=name.replace("/","__")
        raw=bytes.fromhex(action["frame_records_hex"])
        steps=[]
        for pos in range(0,len(raw),8):
            frame,delay=struct.unpack_from("<II",raw,pos)
            steps.append({"frameIndex":frame,"delayTicks":delay})
        bundle[key]={"name":name,"action":action["action"],"static":layers["static"],"adjust":layers.get("adjust",""),"steps":steps,"source":source}
    payload={"schema":"ppt/original-ui-assets@1","source":"krrr/BnbEmuResource/fx","originalAssetsUntouched":True,"assets":bundle,"missingLayers":missing,"matchedObjectCount":len(matched_names),"samples":samples}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text("/* Generated from untouched original FX resources; original pixels and bytes are not edited. */\nwindow.PPT_ORIGINAL_UI_ASSETS = "+json.dumps(payload,separators=(",",":"),ensure_ascii=False)+";\n",encoding="utf-8")
    print(json.dumps({"assets":len(bundle),"missingLayers":len(missing),"originalAssetsUntouched":True,"output":str(args.output)}))
    if not bundle: print("WARNING: no sprite payloads found; inspect samples and missingLayers")
if __name__=="__main__": main()
