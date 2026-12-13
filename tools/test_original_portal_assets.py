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
