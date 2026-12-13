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
    for obj in objects:
        name=obj["name"]
        if obj["category"] or not name.startswith(PREFIXES) or not obj["actions"]: continue
        # Prefer the original neutral/default action; otherwise preserve first listed action.
        action=next((a for a in obj["actions"] if a["action"].startswith("00 ")),obj["actions"][0])
        stem=action["resource"]+"Layer"
        layers={}
        for kind in ("Static","Adjust"):
            rel=(stem+kind+".bin").replace("\\\\","/")
            entry=entries.get(rel.casefold())
            if not entry:
                missing.append(rel);continue
            data=(archive/rel).read_bytes()
            digest=hashlib.sha256(data).hexdigest()
            if entry.get("sha256") and digest!=entry["sha256"]: raise SystemExit("SHA-256 mismatch: "+rel)
            layers[kind.lower()]=base64.b64encode(data).decode("ascii")
        if "static" not in layers: continue
        key=name.replace("/","__")
        raw=bytes.fromhex(action["frame_records_hex"])
        steps=[]
        for pos in range(0,len(raw),8):
            frame,delay=struct.unpack_from("<II",raw,pos)
            steps.append({"frameIndex":frame,"delayTicks":delay})
        bundle[key]={"name":name,"action":action["action"],"static":layers["static"],"adjust":layers.get("adjust",""),"steps":steps,
          "source":{"staticPath":"fx/"+stem+"Static.bin","staticSha256":hashlib.sha256((archive/(stem+"Static.bin")).read_bytes()).hexdigest(),
                    "adjustPath":"fx/"+stem+"Adjust.bin" if "adjust" in layers else None}}
    payload={"schema":"ppt/original-ui-assets@1","source":"krrr/BnbEmuResource/fx","originalAssetsUntouched":True,"assets":bundle,"missingLayers":missing}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text("/* Generated from untouched original FX resources; original pixels and bytes are not edited. */\nwindow.PPT_ORIGINAL_UI_ASSETS = "+json.dumps(payload,separators=(",",":"),ensure_ascii=False)+";\n",encoding="utf-8")
    print(json.dumps({"assets":len(bundle),"missingLayers":len(missing),"originalAssetsUntouched":True,"output":str(args.output)}))
    if not bundle: raise SystemExit("No original UI sprites found")
if __name__=="__main__": main()
