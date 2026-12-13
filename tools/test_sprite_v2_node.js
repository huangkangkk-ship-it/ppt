#!/usr/bin/env node
"use strict";
global.window = global;
require("../web/sprite-v2.js");
require("../web/original-sprites.js");
require("../web/original-characters.js");
require("../web/original-map-tiles.js");
require("../web/original-map-layout.js");
require("../web/original-items.js");
require("../web/item-rules.js");
const crypto = require("node:crypto");
const mapLayout = global.PPT_ORIGINAL_MAP_LAYOUT;
const itemBundle = global.PPT_ORIGINAL_ITEMS;
if (!itemBundle || itemBundle.schema !== "ppt/original-item-sprites@1") throw new Error("original pickup sprite bundle missing");
const itemRules = itemBundle.itemRules;
if (!itemRules || itemRules.items.length !== 143 || itemRules.headerDropPercent !== 60 || itemRules.poolSize !== 32768 || itemRules.maxPoolCursor !== 32767 || itemRules.emptyItem !== 255)
  throw new Error("original ItemAttr rules metadata mismatch");
const itemAttrBytes = PPTSpriteV2.fromBase64(itemRules.sourceData);
if (crypto.createHash("sha256").update(itemAttrBytes).digest("hex") !== itemRules.sha256)
  throw new Error("original ItemAttr source SHA-256 mismatch");
const firstDropItems = itemRules.items.slice(0, 3);
if (firstDropItems.map(x => x.name).join(",") !== "Item/ItemBomb,Item/ItemFire,Item/ItemRoller" || firstDropItems.map(x => x.weight).join(",") !== "3650,2800,2000")
  throw new Error("original Bomb/Fire/Roller item weights mismatch");
if (itemRules.items.filter(x => x.weight > 0).length !== 23) throw new Error("original positive item weight count mismatch");
const originalPool = PPTOriginalItemRules.buildPool(itemRules, mapLayout.itemTable);
if (originalPool.cursor !== 11233) throw new Error("Village00 original item pool weight cursor mismatch");
for (const [itemType, expected] of [[0, 3650], [1, 2800], [2, 2000]]) {
  let count = 0; for (const value of originalPool.pool) if (value === itemType) count++;
  if (count !== expected) throw new Error(`original item type ${itemType} weight mismatch`);
}
const itemPlan = PPTOriginalItemRules.precompute(mapLayout, itemRules, 123456789);
const itemPlanRepeat = PPTOriginalItemRules.precompute(mapLayout, itemRules, 123456789);
if (JSON.stringify(itemPlan.cellHiddenItems) !== JSON.stringify(itemPlanRepeat.cellHiddenItems))
  throw new Error("original deterministic item placement is not repeatable");
const hiddenDrops = itemPlan.cellHiddenItems.filter(Boolean);
if (hiddenDrops.length !== 27) throw new Error("Village00 original hidden item count mismatch");
const hiddenTypeCounts = hiddenDrops.reduce((acc, item) => (acc[item.itemType] = (acc[item.itemType] || 0) + 1, acc), {});
if (hiddenTypeCounts[0] !== 7 || hiddenTypeCounts[1] !== 6 || hiddenTypeCounts[2] !== 8)
  throw new Error("Village00 original Bomb/Fire/Roller drop distribution mismatch");
for (const key of ["power", "speed", "extra"]) {
  const entry = itemBundle.sprites[key];
  if (!entry || !entry.static) throw new Error(`original pickup sprite missing: ${key}`);
  const raw = PPTSpriteV2.fromBase64(entry.static);
  const digest = crypto.createHash("sha256").update(raw).digest("hex");
  if (digest !== entry.sha256) throw new Error(`pickup ${key}: upstream source SHA-256 mismatch`);
  const parsed = PPTSpriteV2.parseSpriteV2(raw);
  const decoded = PPTSpriteV2.compositeLayers(raw, null, "red");
  if (parsed.version !== 2 || !decoded.frameCount || decoded.frameCount !== parsed.frameCount)
    throw new Error(`pickup ${key}: Sprite v2 decode failed`);
  if (!decoded.frames.some(frame => frame.rgba.some((value, index) => index % 4 === 3 && value > 0)))
    throw new Error(`pickup ${key}: no visible original pixels`);
}
const mapBundle = global.PPT_ORIGINAL_MAP_TILES;
if (!mapBundle || mapBundle.theme !== "Tile00") throw new Error("original Tile00 map bundle missing");
if (!mapLayout || mapLayout.mapName !== "Village00" || mapLayout.width !== 15 || mapLayout.height !== 13 || mapLayout.cells.length !== 195 || mapLayout.spawns.length !== 4)
  throw new Error("original Village00 map layout or spawn points missing");
const mapSourceBytes = PPTSpriteV2.fromBase64(mapLayout.sourceData);
if (crypto.createHash("sha256").update(mapSourceBytes).digest("hex") !== mapLayout.sourceSha256)
  throw new Error("Village00 original map source SHA-256 mismatch");
const mapHeader = new DataView(mapSourceBytes.buffer, mapSourceBytes.byteOffset, mapSourceBytes.byteLength);
if (mapHeader.getInt32(12, true) !== mapLayout.width || mapHeader.getInt32(16, true) !== mapLayout.height || mapHeader.getInt32(20, true) !== mapLayout.maxPlayer)
  throw new Error("Village00 source header and decoded map dimensions disagree");
const mapKinds = mapLayout.cells.reduce((acc, cell) => (acc[cell.kind] = (acc[cell.kind] || 0) + 1, acc), {});
if (mapKinds.WALL !== 93 || mapKinds.BOX !== 70 || mapKinds.EMPTY !== 32) throw new Error("Village00 original cell layout count mismatch");
if (!mapLayout.itemTable || mapLayout.itemTable.itemSpawnProb !== 100 || mapLayout.itemTable.weightOverrides.length !== 6 || mapLayout.itemTable.fixedItems.length !== 0)
  throw new Error("Village00 original item spawn table mismatch");
for (const cell of mapLayout.cells) {
  if (cell.groundKey && !mapBundle.tiles[cell.groundKey]) throw new Error(`Village00 ground sprite missing: ${cell.groundKey}`);
  if (cell.blockKey && !mapBundle.tiles[cell.blockKey]) throw new Error(`Village00 block sprite missing: ${cell.blockKey}`);
}
for (const spawn of mapLayout.spawns) {
  const cell = mapLayout.cells.find(c => c.col === spawn.col && c.row === spawn.row);
  if (!cell || cell.kind !== "EMPTY") throw new Error("Village00 spawn point is blocked");
}
const mapTileNames = ["grass", "grass1", "road", "road1", "road2", "box", "boxRed", "boxOrange", "tree", "house", "houseRed", "houseYellow", "fountain", "windmill", "herb"];
for (const name of mapTileNames) {
  const entry = mapBundle.tiles[name];
  if (!entry || !entry.static) throw new Error(`original Tile00 tile missing: ${name}`);
  const raw = PPTSpriteV2.fromBase64(entry.static);
  const digest = crypto.createHash("sha256").update(raw).digest("hex");
  if (digest !== entry.sha256) throw new Error(`Tile00/${name}: upstream source SHA-256 mismatch`);
  const parsed = PPTSpriteV2.parseSpriteV2(raw);
  const decoded = PPTSpriteV2.compositeLayers(raw, null, "red");
  if (!parsed.frameCount || decoded.frameCount !== parsed.frameCount) throw new Error(`Tile00/${name}: Sprite v2 decode failed`);
  let visible = 0;
  for (const frame of decoded.frames) for (let p=3;p<frame.rgba.length;p+=4) if (frame.rgba[p]) visible++;
  if (!visible) throw new Error(`Tile00/${name}: no visible original pixels`);
}
const boxFrameCount = PPTSpriteV2.parseSpriteV2(PPTSpriteV2.fromBase64(mapBundle.tiles.box.static)).frameCount;
const boxBroken = mapBundle.states && mapBundle.states.boxBroken;
if (!boxBroken || boxBroken.steps.length !== 7 || boxBroken.spriteKey !== "box")
  throw new Error("Tile00 original BoxGray Broken ObjectTable state missing");
for (const step of boxBroken.steps) if (step.frameIndex >= boxFrameCount) throw new Error("Tile00 BoxGray break frame index outside Sprite v2");
for (const [key, state] of Object.entries(mapBundle.states)) {
  const tile = mapBundle.tiles[state.spriteKey];
  if (!tile || !state.steps.length) throw new Error(`Tile00 ObjectTable action missing: ${key}`);
  const frameCount = PPTSpriteV2.parseSpriteV2(PPTSpriteV2.fromBase64(tile.static)).frameCount;
  for (const step of state.steps) if (step.frameIndex >= frameCount) throw new Error(`Tile00/${key}: frame index outside original Sprite v2`);
}
const extraCharacters = global.PPT_ORIGINAL_CHARACTERS || {};
for (const id of ["C01", "C02", "C03"]) {
  const extra = extraCharacters[id];
  if (!extra || Object.keys(extra.sprites).length !== 8) throw new Error(`original ${id} sprite bundle missing or incomplete`);
  if (Object.keys(extra.states).length !== 8) throw new Error(`original ${id} ObjectTable states incomplete`);
  let decodedPixels = 0;
  for (const [name, entry] of Object.entries(extra.sprites)) {
    const staticBytes = PPTSpriteV2.fromBase64(entry.static);
    const staticHash = crypto.createHash("sha256").update(staticBytes).digest("hex");
    if (staticHash !== entry.staticSha256) throw new Error(`${id}/${name}: original static layer SHA-256 mismatch`);
    const adjustBytes = entry.adjust ? PPTSpriteV2.fromBase64(entry.adjust) : null;
    if (adjustBytes && crypto.createHash("sha256").update(adjustBytes).digest("hex") !== entry.adjustSha256)
      throw new Error(`${id}/${name}: original adjust layer SHA-256 mismatch`);
    const staticCount = PPTSpriteV2.parseSpriteV2(staticBytes).frameCount;
    const adjustCount = adjustBytes ? PPTSpriteV2.parseSpriteV2(adjustBytes).frameCount : 0;
    const decoded = PPTSpriteV2.compositeLayers(staticBytes, adjustBytes, "red");
    if (!decoded.frameCount || decoded.frameCount !== Math.max(staticCount, adjustCount))
      throw new Error(`${id}/${name}: invalid original Sprite v2 frame count`);
    for (const frame of decoded.frames) for (let p=3;p<frame.rgba.length;p+=4) if (frame.rgba[p]) decodedPixels++;
  }
  for (const [key, state] of Object.entries(extra.states)) {
    const sprite = extra.sprites[state.spriteKey];
    if (!sprite || !state.steps.length) throw new Error(`${id}/${key}: missing original ObjectTable state`);
    const staticFrames = PPTSpriteV2.parseSpriteV2(PPTSpriteV2.fromBase64(sprite.static)).frameCount;
    const adjustFrames = sprite.adjust ? PPTSpriteV2.parseSpriteV2(PPTSpriteV2.fromBase64(sprite.adjust)).frameCount : 0;
    for (const step of state.steps) if (step.frameIndex >= Math.max(staticFrames, adjustFrames)) throw new Error(`${id}/${key}: frame index outside original Sprite v2 layers`);
  }
  if (!decodedPixels) throw new Error(`${id}: no visible decoded original pixels`);
}
const bundle = global.PPT_ORIGINAL_SPRITES;
if (!bundle || bundle.schema !== "ppt/original-sprite-bundle@1") throw new Error("original sprite bundle missing");
const names = Object.keys(bundle.sprites);
if (names.length !== 8) throw new Error(`expected 8 original C00 animations, got ${names.length}`);
let totalFrames = 0, visiblePixels = 0, blueTintDiff = 0;
for (const name of names) {
  const entry = bundle.sprites[name];
  const st = PPTSpriteV2.fromBase64(entry.static);
  const ad = PPTSpriteV2.fromBase64(entry.adjust);
  if (crypto.createHash("sha256").update(st).digest("hex") !== entry.staticSha256)
    throw new Error(`${name}: original C00 static layer SHA-256 mismatch`);
  if (crypto.createHash("sha256").update(ad).digest("hex") !== entry.adjustSha256)
    throw new Error(`${name}: original C00 adjust layer SHA-256 mismatch`);
  const red = PPTSpriteV2.compositeLayers(st, ad, "red");
  const blue = PPTSpriteV2.compositeLayers(st, ad, "red");
  if (red.frameCount <= 0 || red.frameCount !== blue.frameCount) throw new Error(`${name}: frame count mismatch`);
  totalFrames += red.frameCount;
  for (let i = 0; i < red.frames.length; i++) {
    const a = red.frames[i].rgba, b = blue.frames[i].rgba;
    for (let p = 3; p < a.length; p += 4) if (a[p]) visiblePixels++;
    for (let p = 0; p < a.length; p++) if (a[p] !== b[p]) blueTintDiff++;
  }
}
for (const key of ["walkDown","walkLeft","walkRight","walkUp","blink","die","faint","hurrah"]) {
  const state = bundle.states[key];
  if (!state || !state.steps.length) throw new Error(`ObjectTable state missing: ${key}`);
  const frames = PPTSpriteV2.parseSpriteV2(PPTSpriteV2.fromBase64(bundle.sprites[state.spriteKey].static)).frameCount;
  for (const step of state.steps) if (step.frameIndex >= frames) throw new Error(`${key}: frame index outside Sprite v2`);
}
if (!visiblePixels || blueTintDiff) throw new Error("original source pixels were changed by team recoloring");
const bubbleEntry = bundle.effects && bundle.effects.bubble;
if (!bubbleEntry || !bubbleEntry.static) throw new Error("original Bubble00 effect asset missing");
const bubbleBytes = PPTSpriteV2.fromBase64(bubbleEntry.static);
const bubbleSha = crypto.createHash("sha256").update(bubbleBytes).digest("hex");
if (bubbleSha !== bundle.effects.bubbleSha256) throw new Error("Bubble00 original bytes SHA-256 mismatch");
const bubbleAnim = PPTSpriteV2.compositeLayers(bubbleBytes, null, "red");
if (bubbleAnim.frameCount !== 9 || bubbleAnim.frames.length !== 9) throw new Error("Bubble00 Sprite v2 frames failed to decode");
for (const key of ["bubbleLock", "bubbleExp"]) {
  const state = bundle.states[key];
  if (!state || !state.steps.length) throw new Error(`Bubble ObjectTable state missing: ${key}`);
  for (const step of state.steps) if (step.frameIndex >= bubbleAnim.frameCount) throw new Error(`${key}: frame index outside Bubble00 Sprite v2`);
}
if (bundle.states.bubbleLock.steps.at(-1).delayTicks !== 0xffffffff) throw new Error("Bubble lock terminal hold marker changed");

const { deflateSync } = require("node:zlib");
const walkStatic = PPTSpriteV2.fromBase64(bundle.sprites.walkDown.static);
const walkAdjust = PPTSpriteV2.fromBase64(bundle.sprites.walkDown.adjust);
const redWalk = PPTSpriteV2.compositeLayers(walkStatic, walkAdjust, "red");
const blueWalk = PPTSpriteV2.compositeLayers(walkStatic, walkAdjust, "red");
const sheetW = redWalk.width * redWalk.frameCount;
const sheetH = redWalk.height * 2;
const sheet = new Uint8Array(sheetW * sheetH * 4);
for (let row=0;row<2;row++) {
  const frames=row===0?redWalk.frames:blueWalk.frames;
  for(let fi=0;fi<frames.length;fi++) {
    const fr=frames[fi].rgba;
    for(let y=0;y<redWalk.height;y++) {
      const src=y*redWalk.width*4;
      const dst=((row*redWalk.height+y)*sheetW+fi*redWalk.width)*4;
      sheet.set(fr.subarray(src,src+redWalk.width*4),dst);
    }
  }
}
const crcTable=Array.from({length:256},(_,n)=>{let c=n;for(let k=0;k<8;k++)c=(c&1)?(0xedb88320^(c>>>1)):(c>>>1);return c>>>0;});
function crc32(buf){let c=0xffffffff;for(const v of buf)c=crcTable[(c^v)&255]^(c>>>8);return (c^0xffffffff)>>>0;}
function pngChunk(type,data){const t=Buffer.from(type),d=Buffer.from(data),len=Buffer.alloc(4);len.writeUInt32BE(d.length);const crc=Buffer.alloc(4);crc.writeUInt32BE(crc32(Buffer.concat([t,d])));return Buffer.concat([len,t,d,crc]);}
const ihdr=Buffer.alloc(13);ihdr.writeUInt32BE(sheetW,0);ihdr.writeUInt32BE(sheetH,4);ihdr[8]=8;ihdr[9]=6;
const scan=Buffer.alloc(sheetH*(1+sheetW*4));
for(let y=0;y<sheetH;y++){const dst=y*(1+sheetW*4);scan[dst]=0;Buffer.from(sheet.buffer,sheet.byteOffset+y*sheetW*4,sheetW*4).copy(scan,dst+1);}
const png=Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),pngChunk("IHDR",ihdr),pngChunk("IDAT",deflateSync(scan)),pngChunk("IEND",Buffer.alloc(0))]);
console.log("PPT_SPRITE_PREVIEW_BASE64="+png.toString("base64"));
console.log(JSON.stringify({sprites:names.length,totalFrames,visiblePixels,recoloredBytes:blueTintDiff,states:Object.keys(bundle.states)},null,2));
