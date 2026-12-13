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
console.log(JSON.stringify({sprites:names.length,totalFrames,visiblePixels,blueTintChangedBytes:blueTintDiff,states:Object.keys(bundle.states)},null,2));
