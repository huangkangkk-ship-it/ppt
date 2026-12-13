#!/usr/bin/env python3
"""Bundle untouched original Sprite v2 and JPEG artwork for login, lobby and room UI."""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
import struct
from pathlib import Path

PREFIXES=("LoginStage/","SelectServerStage/","Lobby/","Prepare/","GlobalUI/")
EXTRA_FILES={
    "Etc/Room_Num.bin","Etc/SpecialRoomChar.bin","Etc/Dlg_SelectUser.bin",
    "Etc/Dlg_SelectUserBt_Select.bin","Etc/BtOk.bin","Etc/BtCancel.bin",
    "Etc/BtYes.bin","Etc/BtNo.bin",
}
REQUIRED=(
    "LoginStage/CAStage","LoginStage/LO_LogTable00","LoginStage/LO_BtLogOk",
    "Lobby/CAStageRenew","Lobby/LB_Img","Lobby/LB_Bt_T_CreateRenew",
    "Lobby/LB_Bt_T_QuickJoinRenew","Lobby/LB_Bt_T_WaitRoomRenew",
    "Lobby/Dlg_Creat","Lobby/TextBox",
    "Prepare/CAStage","Prepare/Dlg_PRE-RoominfoRenew","Prepare/PRE_Bt_Roominfo",
    "Prepare/PRE_Bt_Ready","Prepare/PRE_Bt_Start","Prepare/PRE_Img",
    "GlobalUI/BtBack","GlobalUI/BtMenu","GlobalUI/MenuDlg_Back",
)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--resource",type=Path,default=Path("resource"))
    ap.add_argument("--output",type=Path,default=Path("web/original-ui-assets.js"))
    args=ap.parse_args()
    archive=args.resource.resolve()/"fx"
    manifest=json.loads((archive/"_idd_manifest.json").read_text(encoding="utf-8"))
    assets={}
    skipped=[]
    for entry in manifest["entries"]:
        rel=entry["file"].replace("\\","/")
        if not rel.casefold().endswith(".bin") or not (rel.startswith(PREFIXES) or rel in EXTRA_FILES):
            continue
        raw=(archive/rel).read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        if entry.get("sha256") and digest!=entry["sha256"]:
            raise SystemExit("Original SHA-256 mismatch: "+rel)
        key=rel[:-4].replace("/","__")
        if raw.startswith(b"\xff\xd8\xff"):
            assets[key]={
                "name":rel[:-4],"format":"jpeg",
                "imageData":"data:image/jpeg;base64,"+base64.b64encode(raw).decode("ascii"),
                "source":{"path":"fx/"+rel,"sha256":digest,"bytes":len(raw)},
            }
            continue
        if len(raw)<16:
            skipped.append({"path":rel,"prefixHex":raw[:24].hex()})
            continue
        frame_count,version,atlas_count=struct.unpack_from("<3I",raw,0)
        if version!=2 or frame_count<1 or atlas_count<1:
            skipped.append({"path":rel,"prefixHex":raw[:24].hex()})
            continue
        assets[key]={
            "name":rel[:-4],"format":"sprite-v2",
            "static":base64.b64encode(raw).decode("ascii"),"adjust":None,
            "frameCount":frame_count,
            "source":{"path":"fx/"+rel,"sha256":digest,"bytes":len(raw)},
        }
    missing=[name for name in REQUIRED if name.replace("/","__") not in assets]
    if missing:
        raise SystemExit("Required original UI assets missing: "+", ".join(missing))
    payload={
        "schema":"ppt/original-ui-assets@1","source":"krrr/BnbEmuResource/fx",
        "originalAssetsUntouched":True,"assets":assets,"skippedNonSpriteFiles":skipped,
    }
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(
        "/* Generated from original FX assets; source bytes are preserved losslessly. */\n"
        "window.PPT_ORIGINAL_UI_ASSETS = "+json.dumps(payload,separators=(",",":"),ensure_ascii=False)+";\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "assets":len(assets),"originalAssetsUntouched":True,
        "jpegBackgrounds":sum(1 for x in assets.values() if x.get("format")=="jpeg"),
        "spriteV2Controls":sum(1 for x in assets.values() if x.get("format")=="sprite-v2"),
        "requiredAssetsVerified":len(REQUIRED),
    },ensure_ascii=False))
if __name__=="__main__":
    main()
