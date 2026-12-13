#!/usr/bin/env node
"use strict";
global.window = global;
require("../web/sprite-v2.js");
require("../web/original-sprites.js");
const bundle = global.PPT_ORIGINAL_SPRITES;
if (!bundle || bundle.schema !== "ppt/original-sprite-bundle@1") throw new Error("original sprite bundle missing");
const names = Object.keys(bundle.sprites);
if (names.length !== 8) throw new Error(`expected 8 original C00 animations, got ${names.length}`);
let totalFrames = 0, visiblePixels = 0, blueTintDiff = 0;
for (const name of names) {
  const entry = bundle.sprites[name];
  const st = PPTSpriteV2.fromBase64(entry.static);
  const ad = PPTSpriteV2.fromBase64(entry.adjust);
  const red = PPTSpriteV2.compositeLayers(st, ad, "red");
  const blue = PPTSpriteV2.compositeLayers(st, ad, "blue");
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
if (!visiblePixels || !blueTintDiff) throw new Error("decoded sprite pixels or team tint missing");
const crypto = require("node:crypto");
const bubbleEntry = bundle.effects && bundle.effects.bubble;
if (!bubbleEntry || !bubbleEntry.static) throw new Error("original Bubble00 effect asset missing");
const bubbleBytes = PPTSpriteV2.fromBase64(bubbleEntry.static);
const bubbleSha = crypto.createHash("sha256").update(bubbleBytes).digest("hex");
if (bubbleSha !== bundle.effects.bubbleSha256) throw new Error("Bubble00 original bytes SHA-256 mismatch");
const bubbleAnim = PPTSpriteV2.buildAnimations({ sprites: { bubble: bubbleEntry } }, "red", 1).bubble;
if (bubbleAnim.frameCount !== 9 || bubbleAnim.canvases.length !== 9) throw new Error("Bubble00 Sprite v2 frames failed to decode");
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
const blueWalk = PPTSpriteV2.compositeLayers(walkStatic, walkAdjust, "blue");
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
console.log(JSON.stringify({sprites:names.length,totalFrames,visiblePixels,blueTintChangedBytes:blueTintDiff,states:Object.keys(bundle.states)},null,2));
