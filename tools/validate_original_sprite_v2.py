#!/usr/bin/env python3
"""Validate and decode the original BnB Sprite v2 layer format (read-only).

The parser checks the 16-byte header, atlas dimensions, 48-byte frame records,
RLE pixel streams (RGB565, BGR24 C0, and split-alpha C1), and frame crops.
It does not rewrite source resources.
"""
from __future__ import annotations
import argparse, hashlib, json, struct
from pathlib import Path

SAMPLES = {
    "fx_C00_WalkDown_A": (
        "fx/Character/C00-WalkDown_ALayerStatic.bin",
        "fx/Character/C00-WalkDown_ALayerAdjust.bin",
    ),
    "fx_C00_Start_A": (
        "fx/Character/C00-Start_ALayerStatic.bin",
        "fx/Character/C00-Start_ALayerAdjust.bin",
    ),
    "EmoTE_C06_EmotionG001": (
        "EmoTE/Character/C06-EmotionG001LayerStatic.bin",
        "EmoTE/Character/C06-EmotionG001LayerAdjust.bin",
    ),
    "CharTE_A09_21_3009": (
        "CharTE/AvatarDeco/A09_21_3009_0LayerStatic.bin",
        "CharTE/AvatarDeco/A09_21_3009_0LayerAdjust.bin",
    ),
}
MAX_PIXELS = 4096 * 4096

def u32(b,p): return struct.unpack_from("<I",b,p)[0]
def i32(b,p): return struct.unpack_from("<i",b,p)[0]
def sha(b): return hashlib.sha256(b).hexdigest()

def decode_rle_color(data, width, height, bpp, label):
    if width <= 0 or height <= 0 or width*height > MAX_PIXELS:
        raise ValueError(f"{label}: invalid dimensions {width}x{height}")
    out=bytearray(width*height*bpp); p=0; x=0; y=0
    while y < height:
        if p >= len(data): raise ValueError(f"{label}: RLE ended at row {y}, x={x}")
        tag=data[p]; p+=1
        if tag & 0x80:
            n=tag & 0x3f
            if n == 0: raise ValueError(f"{label}: zero transparent run at {p-1}")
            x += n
        elif tag & 0x40:
            n=tag & 0x3f
            if n == 0 or p+bpp>len(data): raise ValueError(f"{label}: invalid repeat run at {p-1}")
            px=data[p:p+bpp];p+=bpp
            if x+n>width: raise ValueError(f"{label}: repeat run crosses row {y}")
            for k in range(n):
                q=(y*width+x+k)*bpp;out[q:q+bpp]=px
            x+=n
        else:
            n=tag
            if n == 0 or p+n*bpp>len(data): raise ValueError(f"{label}: invalid literal run at {p-1}")
            if x+n>width: raise ValueError(f"{label}: literal run crosses row {y}")
            q=(y*width+x)*bpp;out[q:q+n*bpp]=data[p:p+n*bpp];p+=n*bpp;x+=n
        if x==width: x=0;y+=1
        elif x>width: raise ValueError(f"{label}: transparent skip crosses row {y}")
    if p != len(data): raise ValueError(f"{label}: {len(data)-p} trailing RLE bytes")
    return out

def decode_alpha(data, count, label):
    out=bytearray();p=0
    while len(out)<count:
        if p>=len(data): raise ValueError(f"{label}: alpha RLE ended early")
        op=data[p];p+=1;n=max(op&63,1)
        if op&128: out.extend(bytes(n))
        elif op&64:
            if p>=len(data): raise ValueError(f"{label}: alpha repeat missing value")
            out.extend(bytes([data[p]])*n);p+=1
        else:
            if p+n>len(data): raise ValueError(f"{label}: alpha literal truncated")
            out.extend(data[p:p+n]);p+=n
    if len(out)!=count or p!=len(data): raise ValueError(f"{label}: alpha RLE size/trailing mismatch")
    return out

def decode_atlas(payload,w,h,label):
    if not payload: return {"encoding":"empty","decoded_pixels":0,"sha256":sha(b"")}
    if payload[0]==0xc0:
        pixels=decode_rle_color(payload[1:],w,h,3,label+"/C0")
        return {"encoding":"BGR24-RLE-C0","decoded_pixels":w*h,"decoded_color_sha256":sha(pixels)}
    if payload[0]==0xc1:
        if len(payload)<5: raise ValueError(f"{label}: short C1 header")
        alpha_off=u32(payload,1)
        if alpha_off<5 or alpha_off>=len(payload): raise ValueError(f"{label}: bad C1 alpha offset {alpha_off}")
        color=decode_rle_color(b"\\xc0"+payload[5:alpha_off],w,h,3,label+"/C1-color")
        alpha=decode_alpha(payload[alpha_off:],w*h,label+"/C1-alpha")
        return {"encoding":"BGR24-RLE-C1-split-alpha","decoded_pixels":w*h,
                "decoded_color_sha256":sha(color),"decoded_alpha_sha256":sha(alpha)}
    pixels=decode_rle_color(payload,w,h,2,label+"/RGB565")
    return {"encoding":"RGB565-RLE","decoded_pixels":w*h,"decoded_rgb565_sha256":sha(pixels)}

def parse_sprite(raw,label):
    if len(raw)<16: raise ValueError(f"{label}: shorter than Sprite v2 header")
    frame_count,version,atlas_count,reserved=struct.unpack_from("<4I",raw)
    if version!=2: raise ValueError(f"{label}: version {version} != 2")
    if not (1<=frame_count<=65536 and 1<=atlas_count<=65536):
        raise ValueError(f"{label}: unreasonable frame/atlas counts {frame_count}/{atlas_count}")
    table_end=16+atlas_count*8+frame_count*48
    if table_end>len(raw): raise ValueError(f"{label}: frame/atlas tables exceed file")
    dims=[]
    p=16
    for _ in range(atlas_count):
        h,w=struct.unpack_from("<2I",raw,p);p+=8
        if w*h>MAX_PIXELS: raise ValueError(f"{label}: atlas dimensions exceed limit")
        dims.append((w,h))
    frames=[]
    for i in range(frame_count):
        f=struct.unpack_from("<12i",raw,p);p+=48
        hot_x,hot_y,flag,atlas,left,top,right,bottom,canvas_w,canvas_h,trim_x,trim_y=f
        if atlas<0 or atlas>=atlas_count: raise ValueError(f"{label}: frame {i} invalid atlas {atlas}")
        w,h=dims[atlas]
        if left<0 or top<0 or right<left or bottom<top or right>w or bottom>h:
            raise ValueError(f"{label}: frame {i} crop outside atlas {w}x{h}")
        frames.append({"hot_x":hot_x,"hot_y":hot_y,"flag":flag,"atlas":atlas,
                       "left":left,"top":top,"right":right,"bottom":bottom,
                       "width":right-left,"height":bottom-top,
                       "canvas_width":canvas_w,"canvas_height":canvas_h,
                       "trim_x":trim_x,"trim_y":trim_y})
    atlases=[]
    for i,(w,h) in enumerate(dims):
        if p+4>len(raw): raise ValueError(f"{label}: atlas {i} length missing")
        n=u32(raw,p);p+=4
        if n>len(raw)-p: raise ValueError(f"{label}: atlas {i} payload truncated")
        payload=raw[p:p+n];p+=n
        atlases.append({"index":i,"width":w,"height":h,"data_length":n,
                        **decode_atlas(payload,w,h,f"{label}/atlas{i}")})
    if p!=len(raw): raise ValueError(f"{label}: {len(raw)-p} trailing bytes")
    nonempty=[f for f in frames if f["width"] and f["height"]]
    return {"size":len(raw),"sha256":sha(raw),"frame_count":frame_count,
            "version":version,"atlas_count":atlas_count,"header_reserved":reserved,
            "atlases":atlases,"nonempty_frames":len(nonempty),
            "max_frame_width":max((f["width"] for f in nonempty),default=0),
            "max_frame_height":max((f["height"] for f in nonempty),default=0),
            "anchor_bounds":{
                "min_x":min((-f["hot_x"] for f in nonempty),default=0),
                "min_y":min((-f["hot_y"] for f in nonempty),default=0),
                "max_x":max((-f["hot_x"]+f["width"] for f in nonempty),default=0),
                "max_y":max((-f["hot_y"]+f["height"] for f in nonempty),default=0),
            }}

def parse_object_table_leaf_states(raw):
    count=u32(raw,0);p=4;entries=[]
    if count>200000: raise ValueError("unreasonable ObjectTable name count")
    for _ in range(count):
        n=u32(raw,p);p+=4
        if n>4096 or p+n+4>len(raw): raise ValueError("bad ObjectTable name")
        name=raw[p:p+n].decode("latin1");p+=n
        off=u32(raw,p);p+=4
        entries.append((name,off))
    leaves={}
    for name,off in entries:
        if off==0xffffffff: continue
        q=off;state_count=u32(raw,q);q+=4
        if state_count>4096: raise ValueError(f"bad state count: {name}")
        states=[]
        for _ in range(state_count):
            n=u32(raw,q);q+=4
            if n>512 or q+n+4>len(raw): raise ValueError(f"bad state name: {name}")
            state=raw[q:q+n].decode("latin1").rstrip("\\x00");q+=n
            n=u32(raw,q);q+=4
            if n>512 or q+n+4>len(raw): raise ValueError(f"bad sprite path: {name}/{state}")
            sprite=raw[q:q+n].decode("latin1").rstrip("\\x00");q+=n
            step_count=u32(raw,q);q+=4
            if step_count>16384 or q+step_count*8>len(raw): raise ValueError(f"bad step list: {name}/{state}")
            steps=[]
            for _ in range(step_count):
                frame=u32(raw,q);ticks=i32(raw,q+4);q+=8
                steps.append({"frame_index":frame,"delay_ticks":ticks,"delay_ms":ticks*30 if ticks>0 else 500})
            states.append({"name":state,"sprite_path":sprite,"steps":steps})
        leaves[name]=states
    return leaves

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--resource",type=Path,default=Path("resource"))
    ap.add_argument("--output",type=Path,default=Path("build/original-assets/sprite-v2-validation.json"))
    args=ap.parse_args();root=args.resource.resolve()
    report={"schema":"ppt/original-sprite-v2-validation@1","original_assets_untouched":True,"samples":{}}
    for name,pair in SAMPLES.items():
        report["samples"][name]={}
        for kind,rel in zip(("static","adjust"),pair):
            path=root/rel
            report["samples"][name][kind]={"path":rel,**parse_sprite(path.read_bytes(),rel)}
    # The fx ObjectTable leaf stores animation steps as (frameIndex:u32, delayTicks:i32).
    # Validate the named C00 Walk Down state against the Sprite v2 frame table.
    ot_path=root/"fx/ObjectTable/ObjectTable.bin"
    leaves=parse_object_table_leaf_states(ot_path.read_bytes())
    c00=leaves.get("Character/C00_A")
    if c00 is None: raise ValueError("ObjectTable leaf Character/C00_A missing")
    walk=next((st for st in c00 if st["name"].lower().endswith("walk down")),None)
    if walk is None: raise ValueError("Character/C00_A Walk Down state missing")
    walk_sprite=report["samples"]["fx_C00_WalkDown_A"]["static"]
    for step in walk["steps"]:
        if step["frame_index"]>=walk_sprite["frame_count"]:
            raise ValueError(f"ObjectTable frame index {step['frame_index']} exceeds sprite frame count")
    report["object_table"]={"leaf":"Character/C00_A","state":walk["name"],
        "sprite_path":walk["sprite_path"],"steps":walk["steps"],
        "tick_ms":30,"sprite_frame_count":walk_sprite["frame_count"]}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({
        "samples":{name:{kind:{"frames":v["frame_count"],"atlases":v["atlas_count"],
        "encodings":sorted({a["encoding"] for a in v["atlases"]})}
        for kind,v in sample.items()} for name,sample in report["samples"].items()},
        "object_table":report["object_table"]
    },ensure_ascii=False,indent=2))
if __name__=="__main__": raise SystemExit(main())
