#!/usr/bin/env python3
"""Smoke-test every original UI sprite referenced by the portal screens."""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path

def bundle(path: Path, symbol: str):
    text = path.read_text(encoding="utf-8")
    prefix = f"window.{symbol} = "
    if prefix not in text:
        raise SystemExit(f"Missing {symbol} in {path}")
    return json.loads(text.split(prefix, 1)[1].strip().rstrip(";"))


def jpeg_size(data_url: str):
    import base64
    raw = base64.b64decode(data_url.split(",", 1)[1])
    pos = 2
    while pos + 9 < len(raw):
        if raw[pos] != 0xFF:
            pos += 1
            continue
        marker = raw[pos + 1]
        length = int.from_bytes(raw[pos + 2:pos + 4], "big")
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            return (int.from_bytes(raw[pos + 7:pos + 9], "big"),
                    int.from_bytes(raw[pos + 5:pos + 7], "big"))
        pos += 2 + length
    raise SystemExit("Could not read original JPEG dimensions")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--web", type=Path, default=Path("web"))
    web = parser.parse_args().web
    ui = bundle(web / "original-ui-assets.js", "PPT_ORIGINAL_UI_ASSETS")
    portal_ui = (web / "portal-ui.js").read_text(encoding="utf-8")
    portal = (web / "portal.js").read_text(encoding="utf-8")
    html = (web / "index.html").read_text(encoding="utf-8")

    referenced = sorted(set(re.findall(
        r'"((?:LoginStage|SelectServerStage|Lobby|Prepare|GlobalUI|Etc)__[A-Za-z0-9_-]+)"',
        portal_ui,
    )))
    missing = [key for key in referenced if key not in ui["assets"]]
    if missing:
        raise SystemExit("Portal references missing original assets: " + ", ".join(missing))

    for key in ("LoginStage__CAStage", "Lobby__CAStageRenew", "Prepare__CAStage"):
        if ui["assets"][key].get("format") != "jpeg":
            raise SystemExit(f"Original stage background is not preserved as JPEG: {key}")
        if jpeg_size(ui["assets"][key]["imageData"]) != (800, 600):
            raise SystemExit(f"Original stage background is not 800×600: {key}")
    if "width:min(100vw,133.333dvh)" not in html or "height:min(75vw,100dvh)" not in html:
        raise SystemExit("Portal does not preserve the original 4:3 stage coordinate surface")

    chars = bundle(web / "original-characters.js", "PPT_ORIGINAL_CHARACTERS")
    base = bundle(web / "original-sprites.js", "PPT_ORIGINAL_SPRITES")
    if "walkDown" not in base.get("sprites", {}):
        raise SystemExit("Original C00 character walkDown sprite is missing")
    for character_id in ("C01", "C02", "C03"):
        character = chars.get(character_id)
        if not character or "walkDown" not in character.get("states", {}) or "walkDown" not in character.get("sprites", {}):
            raise SystemExit(f"Original character bundle incomplete: {character_id}")

    script_order = re.findall(r'<script[^>]+src=["\']([^"\']+)', html)
    required_order = ["original-ui-assets.js", "portal-ui.js", "original-characters.js", "portal.js"]
    positions = [script_order.index(name) if name in script_order else -1 for name in required_order]
    if any(position < 0 for position in positions) or positions != sorted(positions):
        raise SystemExit("Original UI/character scripts are missing or loaded in the wrong order")
    if 'login:{"loginForm":["LoginStage__LO_Bt1P"]}' not in portal_ui:
        raise SystemExit("Offline login is not mapped to the original one-player button")
    if "PPTOriginalPortalUI?.setSeatAvatar" not in portal:
        raise SystemExit("Room seats are not wired to original character sprites")
    if 'id="quickJoinBtn"' not in html or '$("quickJoinBtn").addEventListener' not in portal:
        raise SystemExit("Local quick-join control is not wired")
    if 'button.id="enterRoomBtn"' not in portal or 'enterRoomBtn:["Lobby__LB_Bt_T_WaitRoomRenew"]' not in portal_ui:
        raise SystemExit("Room-entry control is not mapped to the original wait-room sprite")
    if 'window.PPTOriginalPortalUI?.show("lobbyScreen")' not in portal:
        raise SystemExit("Dynamically rendered room entries do not reapply original UI sprites")

    print(json.dumps({
        "referencedOriginalUiAssets": len(referenced),
        "verifiedOriginalUiAssets": len(referenced) - len(missing),
        "jpegStageBackgrounds": 3,
        "originalCharacters": ["C00", "C01", "C02", "C03"],
        "scriptOrder": script_order,
        "originalAssetsUntouched": ui.get("originalAssetsUntouched") is True,
    }, ensure_ascii=False))

if __name__ == "__main__":
    main()
